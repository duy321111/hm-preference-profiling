"""Approved 34-column CP2 schema and detailed timing aggregates."""
from pyspark.sql import functions as F
CALENDARS = (("weekday",7),("month",12),("quarter",4))
CORE_COLUMNS = ["customer_id","cutoff_date","purchase_days_30d","purchase_days_90d",
 "purchase_days_365d","purchase_days_all","last_purchase_date","first_purchase_date",
 "median_gap_days","gap_cv","last_gap_days"]
PROFILE_COLUMNS = CORE_COLUMNS + [f"purchase_days_{label}_{v:02d}_365d"
 for label,size in CALENDARS for v in range(1,size+1)]

def add_timing_details(profile,days,cutoff):
    age=F.datediff(F.lit(cutoff),"t_dat")
    values={"weekday":F.pmod(F.dayofweek("t_dat")+5,F.lit(7))+1,
            "month":F.month("t_dat"),"quarter":F.quarter("t_dat")}
    aggs=[F.sum(F.when(age.between(0,n-1),1).otherwise(0)).alias(f"purchase_days_{n}d") for n in (30,90)]
    aggs += [F.min("t_dat").alias("first_purchase_date"),F.avg("gap").alias("_mean_gap"),
             F.stddev_pop("gap").alias("_std_gap"),F.max(F.struct("t_dat","gap")).alias("_latest")]
    counts=["purchase_days_30d","purchase_days_90d"]
    for label,size in CALENDARS:
        for v in range(1,size+1):
            name=f"purchase_days_{label}_{v:02d}_365d";counts.append(name)
            aggs.append(F.sum(F.when(age.between(0,364)&(values[label]==v),1).otherwise(0)).alias(name))
    result=profile.join(days.groupBy("customer_id").agg(*aggs),"customer_id","left").fillna(0,subset=counts)
    return (result.withColumn("gap_cv",F.when(F.col("purchase_days_all")>=3,F.col("_std_gap")/F.col("_mean_gap")))
      .withColumn("last_gap_days",F.when(F.col("purchase_days_all")>=2,F.col("_latest.gap")))
      .drop("_mean_gap","_std_gap","_latest"))

def validate_timing_details(profile):
    invalid=F.col("customer_id").isNull()|F.col("cutoff_date").isNull()
    ordered=["purchase_days_30d","purchase_days_90d","purchase_days_365d","purchase_days_all"]
    for name in ordered: invalid=invalid|F.col(name).isNull()|(F.col(name)<0)
    for a,b in zip(ordered,ordered[1:]): invalid=invalid|(F.col(a)>F.col(b))
    cold=F.col("purchase_days_all")==0
    for name in ["first_purchase_date","last_purchase_date"]:
        invalid=invalid|(cold&F.col(name).isNotNull())|(~cold&F.col(name).isNull())
    invalid=invalid|(F.col("first_purchase_date")>F.col("last_purchase_date"))|(F.col("last_purchase_date")>F.col("cutoff_date"))
    for name,minimum in [("median_gap_days",3),("gap_cv",3),("last_gap_days",2)]:
        v=F.col(name)
        invalid=invalid|((F.col("purchase_days_all")<minimum)&v.isNotNull())
        invalid=invalid|((F.col("purchase_days_all")>=minimum)&(v.isNull()|F.isnan(v)|(v<0)))
        if name!="gap_cv": invalid=invalid|((F.col("purchase_days_all")>=minimum)&(v<=0))
    invalid=invalid|(F.col("last_gap_days")>F.datediff("last_purchase_date","first_purchase_date"))
    for label,size in CALENDARS:
        counts=[F.col(f"purchase_days_{label}_{v:02d}_365d") for v in range(1,size+1)]
        invalid=invalid|(sum(counts)!=F.col("purchase_days_365d"))
        for count in counts: invalid=invalid|count.isNull()|(count<0)
    for q in range(1,5):
        months=sum(F.col(f"purchase_days_month_{m:02d}_365d") for m in range(3*q-2,3*q+1))
        invalid=invalid|(months!=F.col(f"purchase_days_quarter_{q:02d}_365d"))
    if profile.where(invalid).limit(1).count(): raise ValueError("Invalid approved timing profile")
