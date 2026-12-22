BEGIN TRANSACTION;

CREATE TABLE articles AS
SELECT *
FROM read_csv(
    getvariable('articles_csv'), header = true, delim = ',',
    types = {'article_id': 'VARCHAR', 'product_code': 'VARCHAR'}
);

CREATE TABLE customers AS
SELECT *
FROM read_csv(
    getvariable('customers_csv'), header = true, delim = ',',
    types = {'customer_id': 'VARCHAR', 'postal_code': 'VARCHAR'}
);

CREATE TABLE transactions AS
SELECT *
FROM read_csv(
    getvariable('transactions_csv'), header = true, delim = ',',
    columns = {
        't_dat': 'DATE',
        'customer_id': 'VARCHAR',
        'article_id': 'VARCHAR',
        'price': 'DOUBLE',
        'sales_channel_id': 'INTEGER'
    }
)
WHERE (getvariable('start_date') IS NULL OR t_dat >= getvariable('start_date'))
  AND (getvariable('end_date') IS NULL OR t_dat <= getvariable('end_date'));

COMMIT;
