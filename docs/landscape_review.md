# M1: khảo sát các hướng và đề xuất của nhóm

Đầu ra của M1 trong [đề bài](project2.md). Bản này gộp phần khảo sát của Duy ([PR 12](https://github.com/duy321111/hm-preference-profiling/pull/12)) với số liệu tính trên dữ liệu H&M. Con số nào lấy từ notebook nào thì ghi ở [phần cuối](#nguồn-số-liệu).

## 1. Đề xuất

Dựng **hồ sơ sở thích cho từng khách** từ lịch sử mua, rồi dùng chung hồ sơ đó cho cả ba câu hỏi.

| Câu hỏi | Cách làm | Khách chưa mua lần nào |
|---|---|---|
| **NBP**: gợi ý món nào | Hai bước. Bước một gom món từ hai nguồn: món mà những khách mua giống mình hay mua (CF), và hàng đang bán chạy. Bước hai xếp hạng, món nào hợp hồ sơ của khách thì được cộng điểm | Hàng bán chạy theo nhóm tuổi |
| **NBC**: qua kênh nào | Kênh khách đã dùng nhiều ngày nhất | Online |
| **NBT**: vào lúc nào | Chọn những khách nhiều khả năng mua trong 28 ngày tới, dựa vào số ngày mua gần đây và lần mua cuối. Mỗi kỳ tính lại một lần, khách có tên trong kỳ nào thì tiếp cận kỳ đó. Không hẹn ngày riêng cho từng người | Chưa có cách, vì chưa có lần mua nào để tính |

Riêng NBP còn một lỗ hổng: cả hai nguồn món đều chưa gợi ý được món mới, chưa bán lần nào. M4 cần thử nguồn thứ ba, chọn món theo thuộc tính ([mục 8](#8-hạn-chế)).

Lý do chính: ở cả ba câu hỏi, dùng lịch sử mua của từng khách cho kết quả tốt hơn coi ai cũng như nhau, và tốt hơn chia khách theo nhóm tuổi.

| Đoán ở ngày 28/7/2020, xem 28 ngày sau | Ai cũng như nhau | Theo nhóm tuổi | Theo từng khách |
|---|---|---|---|
| NBP: khách mua ít nhất 1 trong 12 món được gợi ý | 4,92% | 5,19% | **5,99%** |
| NBC: đoán đúng kênh của ngày mua tới | 54,6% | 54,6% | **75,8%** |
| NBT: khách được chọn có mua thật | 16,2% | 17,3% | **55,2%** |

NBP tính trên mọi khách có mua trong 28 ngày đó. NBC tính trên những người trong số này đã từng mua trước ngày chốt. NBT tính trên mọi khách đã từng mua, mỗi cách chọn ra 10%. Dữ liệu bắt đầu từ 20/9/2018, nên "khách mới" trong bài là khách chưa mua lần nào từ ngày đó. Nhóm thử lại ở ba ngày khác (28/7/2019, 31/1/2020, 30/6/2020), cột "theo từng khách" vẫn cao nhất ở cả ba câu hỏi.

Riêng NBP thì hồ sơ một mình chưa đủ. Chấm trên cùng một nhóm khách, hồ sơ trúng 5,88%, ghép thêm món từ CF và hàng bán chạy thì lên 7,63%. Bảng đầy đủ ở [mục 5](#5-vì-sao-chọn-vậy).

Tất cả mới là các luật đếm, chưa phải model.

## 2. Hồ sơ sở thích khác gì segment và gợi ý?

Ví dụ một khách thật, 44 tuổi, đã mua 10 món tính đến 28/7/2020:

| | Hồ sơ sở thích | Segment (phân nhóm) | Recommendation (gợi ý) |
|---|---|---|---|
| Trả lời câu gì | Khách **này** thích gì? | Khách này thuộc **nhóm** nào? | Nên **đưa món nào** cho khách này? |
| Ở khách ví dụ | 5 trên 10 món là đầm. 4 trên 5 ngày mua rơi vào tháng 6 và 7. Đi cửa hàng 3 ngày, mua online 2 ngày. Giá từ 14,99 đến 24,99 (đã nhân 590, không phải tiền thật) | Nhóm 35 đến 44 tuổi. Ai trong nhóm cũng được coi như nhau | Danh sách 12 món, món hợp nhất đứng đầu |
| Mỗi dòng là | Một khách | Một nhóm khách | Một khách và một món |
| Dùng vào việc gì | Làm đầu vào cho NBP, NBC, NBT | Lên chiến dịch chung, làm báo cáo | Đem đi gợi ý |

Hồ sơ là mô tả, chưa phải hành động. NBP, NBC, NBT là bước dùng hồ sơ để quyết định.

NBC cho thấy rõ segment theo tuổi bỏ mất gì. Nhóm tuổi nào cũng mua online nhiều hơn mua ở cửa hàng, nên đoán kênh theo tuổi cho ra đúng một câu trả lời với mọi khách: online. Hồ sơ thì nhận ra được những khách quen đi cửa hàng.

## 3. Ba câu hỏi, và dữ liệu trả lời được tới đâu

| | Nên hỏi gì khi làm thật | Dữ liệu H&M trả lời được | Chưa trả lời được |
|---|---|---|---|
| **NBP** | Gợi ý món nào? | Trong 28 ngày sau, khách có mua món được gợi ý không | Khách đã xem món nào. Gợi ý có làm khách mua thêm không |
| **NBC** | Tiếp cận qua cửa hàng, online, email hay push? | Lần tới khách mua ở cửa hàng hay online | Email và push, vì dữ liệu không ghi H&M đã gửi gì cho ai |
| **NBT** | Tiếp cận vào lúc nào? | Khách có mua trong 28 ngày tới không | Gửi lúc nào thì khách phản hồi. Dữ liệu chỉ có ngày mua, không có giờ |

## 4. Bảy hướng đã xem

### Ưu và nhược điểm nói chung

| Hướng | Ý tưởng | Điểm mạnh | Điểm yếu | Khi nào dùng |
|---|---|---|---|---|
| **Most-popular** | Gợi ý món đang bán chạy, cho mọi người hoặc cho từng nhóm khách | Dễ làm. Dùng được cho khách mới | Ai cũng nhận gần như cùng một danh sách. Món mới chưa có lượt bán thì không lên được | Làm mốc so sánh và làm phương án dự phòng |
| **Hồ sơ theo luật** | Đếm lịch sử mua của từng khách: nhóm hàng, màu, mức giá, kênh, số ngày mua. Có thể tính lần mua gần đây nặng hơn | Dễ giải thích, kiểm tra lại được trên dữ liệu gốc. Dùng chung cho NBP, NBC, NBT | Khách mua ít thì hồ sơ dễ lệch, khách mới thì trống. Giá đã mua chỉ cho biết khách đã chi bao nhiêu, chưa cho biết sẵn sàng chi bao nhiêu | Khi cần hiểu từng khách và có lịch sử mua |
| **Content-based** | Chấm điểm món theo mức khớp giữa thuộc tính món và hồ sơ khách | Gợi ý được món mới, vì chỉ cần biết thuộc tính. Nói được lý do | Dễ gợi ý mãi những thứ khách đã mua. Phụ thuộc vào thuộc tính có đúng không | Khi món có thuộc tính tốt và hàng thay đổi nhanh |
| **Collaborative filtering (CF)** | Tìm những khách mua giống nhau, rồi gợi ý món người này mua mà người kia chưa mua. Cách hay dùng là ALS: học cho mỗi khách và mỗi món một dãy số từ bảng ai mua gì | Tìm ra được món liên quan mà thuộc tính không nói lên. Không cần mô tả món | Không dùng được cho khách mới và món mới. Khó giải thích vì sao gợi ý | Khi khách và món đều có nhiều lượt mua |
| **Hybrid hai tầng** | Tầng một gom vài trăm món từ nhiều nguồn. Tầng hai xếp hạng số món đó cho từng khách | Ghép được điểm mạnh của nhiều hướng. Không phải chấm điểm cả trăm nghìn món | Nhiều phần phải chỉnh. Món không lọt tầng một thì tầng hai không cứu được | Khi danh mục lớn và đo được riêng từng tầng |
| **Contextual bandit** | Thử nhiều cách tiếp cận trên khách thật, cách nào được phản hồi tốt thì dùng nhiều hơn | Tự học từ phản hồi. Hợp với câu hỏi kênh nào, lúc nào | Phải có nhật ký: đã gửi gì, cho ai, khách phản hồi ra sao. Lúc thử sẽ có khách nhận lựa chọn chưa tốt | Khi hệ thống đã gửi tin thật và ghi lại phản hồi |
| **LLM** | Dùng mô hình ngôn ngữ đọc mô tả món để rút ra thuộc tính, hoặc viết lời giải thích cho gợi ý | Hiểu được mô tả viết tự do | Tốn tiền, chậm. Hỏi hai lần có thể ra hai câu trả lời. Lời giải thích phải so lại với lịch sử mua thật | Khi thuộc tính có sẵn không đủ, và chỉ trên danh sách ngắn |

### Trên dữ liệu của nhóm

| Hướng | Dữ liệu cho thấy gì | Nhóm dùng thế nào |
|---|---|---|
| **Most-popular** | Trúng 4,92% khách. Hàng bán chạy đổi nhanh: sau 4 tuần chỉ còn 27 trong 100 món | **Mốc so sánh.** Bản theo tuổi dùng cho khách mới |
| **Hồ sơ theo luật** | Đoán đúng kênh 75,8%. Chọn khách sắp mua đúng 55,2% | **Nền cho cả ba câu hỏi** |
| **Content-based** | Xếp lại 200 món bán chạy theo hồ sơ thì trúng 5,99% khách. Chỉ cho gợi ý nhóm hàng khách hay mua thì còn 4,03%. Cách này kém cộng điểm ở cả bốn ngày chốt, hai ngày còn kém cả hàng bán chạy | **Dùng ở bước xếp hạng.** Cộng điểm cho món hợp gu, không lọc bỏ món khác |
| **CF** | Một bản CF đơn giản trúng 7,01% khách, hơn hồ sơ một mình (5,88%). Nhưng chỉ khoảng một nửa số khách có món từ CF, và 11,4% món khách mua là món mới, CF không gợi ý được | **Nguồn món chính cho NBP**, nhưng không dùng một mình |
| **Hybrid hai tầng** | Chỉ xếp lại 200 món bán chạy thì giỏi đến đâu cũng chỉ trúng nhiều nhất 29,6% khách, nên phải gom thêm món. Ghép CF, hàng bán chạy và hồ sơ thì trúng 7,63%, cao nhất trong các cách đã thử | **Chọn cho NBP** |
| **Contextual bandit** | Không có nhật ký gửi và phản hồi, nên không học được mà cũng không chấm được | **Chưa dùng.** Đưa vào phần thiết kế ở M5 |
| **LLM** | Thuộc tính cần dùng đã có sẵn trong bảng `articles`. Kể cả món mới: 97,5% biết nhóm hàng, món nào cũng có mô tả | **Chưa cần** |

## 5. Vì sao chọn vậy

**Sao không dùng một mình CF cho NBP, như đề bài gợi ý?** Nhóm thử một bản CF đơn giản: đếm xem khách mua món này hay mua thêm món nào. Nó trúng nhiều hơn hồ sơ một mình ở ba trong bốn ngày chốt. Nhưng ghép cả hai với hàng bán chạy thì cao nhất ở cả bốn ngày:

| Ngày chốt | Hàng bán chạy | Hồ sơ | CF | CF và hàng bán chạy | Ghép cả ba | Phần hồ sơ thêm vào |
|---|---|---|---|---|---|---|
| 28/7/2019 | 3,78% | 4,11% | 6,80% | 6,84% | **6,90%** | 0,06 điểm (sai số 0,14) |
| 31/1/2020 | 4,95% | 6,45% | 6,28% | 6,46% | **7,41%** | 0,96 điểm (sai số 0,16) |
| 30/6/2020 | 2,47% | 3,95% | 6,44% | 6,45% | **6,90%** | 0,45 điểm (sai số 0,14) |
| 28/7/2020 | 4,95% | 5,88% | 7,01% | 7,15% | **7,63%** | 0,48 điểm (sai số 0,15) |

So sánh CF với hồ sơ ở đây không hoàn toàn ngang nhau: hồ sơ chỉ được chọn trong 200 món bán chạy, còn CF được lấy cả món ngoài danh sách đó.

Hồ sơ đóng góp thêm ở ba ngày, riêng 28/7/2019 thì coi như không. Phần thêm này chủ yếu đến từ khách không có món nào từ CF. Với khách đã có món từ CF thì hai trong bốn ngày gần như không thêm gì. M4 cần chấm riêng hai nhóm khách này. CF chỉ có món để gợi ý cho những khách có mua trong 42 ngày trước đó, tức khoảng một nửa. Và CF chỉ trả lời được "món nào", còn kênh và thời điểm vẫn cần hồ sơ.

Bảng này chấm trên 1/4 số khách, hồ sơ chưa tính mức giá, nên lệch một chút so với bảng ở mục 1.

**Sao không chia segment cho đơn giản?** Tuỳ chia theo cái gì. Chia theo **tuổi** thì không đủ: NBP và NBT chỉ hơn "ai cũng như nhau" một chút, NBC thì không hơn gì, vì nhóm tuổi nào cũng mua online nhiều hơn.

Chia theo **thói quen mua** thì khác. Với NBT, chia khách thành 9 ô theo lần mua cuối (trong 28 ngày, trong 90 ngày, lâu hơn) và số ngày mua trong 180 ngày (dưới 3, từ 3 đến 5, từ 6), rồi chọn từ những ô hay mua nhất. Kết quả gần bằng cách nhóm chọn:

| Ngày chốt | Theo tuổi | 9 ô theo thói quen mua | Cách nhóm chọn |
|---|---|---|---|
| 28/7/2019 | 21,0% | 57,5% | 58,8% |
| 31/1/2020 | 18,7% | 53,4% | 54,3% |
| 30/6/2020 | 19,5% | 54,7% | 56,5% |
| 28/7/2020 | 17,3% | 53,5% | 55,2% |

Vậy ở NBT, phần hơn chủ yếu nhờ dùng thói quen mua thay cho tuổi, không phải nhờ xét riêng từng người. Nhóm vẫn chọn dựng hồ sơ vì muốn chia 9 ô thì cũng phải tính số ngày mua và lần mua cuối của từng khách trước, và cùng hồ sơ đó dùng được cho cả NBP, NBC. Nếu khi làm thật cần thứ gì đơn giản cho NBT thì 9 ô là đủ dùng.

**Sao không hẹn ngày theo nhịp mua riêng của từng khách?** Ý này nghe hợp lý, EDA giao dịch của Duy cũng đề xuất thử. Kết quả thử thì không ủng hộ. Hơn một nửa số khách (55,3%) mới có từ 3 ngày mua trở xuống, chưa đủ để tính nhịp. Với những khách tính được, chọn theo ngày hẹn riêng thì 43,0% mua thật, còn chọn cùng số khách đó theo số ngày mua gần đây thì 54,2%. Kết quả giống nhau ở cả bốn ngày thử, kể cả với khách đã mua từ 20 ngày trở lên. Luật này có phần khắt khe, vì bỏ qua khách vừa quá ngày hẹn. Tính cả khách quá hẹn tới 28 ngày thì nhịp riêng vẫn thua ở cả bốn ngày, nhưng chỉ thua 1,4 đến 3,3 điểm.

**Sao không dùng bandit cho NBT, dù đề bài gợi ý?** Bandit phải biết đã gửi gì cho ai và khách phản hồi thế nào. H&M không công bố phần đó. Khi có hệ thống gửi thật thì đây là hướng nên quay lại đầu tiên.

### Khi nào thì đổi ý

Chỉ đổi khi hơn rõ ở cả bốn ngày chốt: từ 1 điểm trở lên với NBC và NBT, lớn hơn sai số với NBP. Ví dụ, không tính lúc cửa hàng đóng cửa thì NBC chỉ hơn 0,1 và 0,4 điểm ở hai ngày chốt, hai ngày còn lại không đổi, nên chưa đáng đổi luật.

| Nếu thấy | Thì |
|---|---|
| Chỉnh trọng số xong mà thêm hồ sơ vẫn không hơn CF cộng hàng bán chạy | Bỏ hồ sơ khỏi NBP, chỉ giữ cho NBC và NBT |
| ALS hoặc cách khác trúng hơn bản CF đếm đơn giản, trên cùng cách chấm | Thay nguồn CF |
| Có luật đoán kênh đúng hơn 75,8% trên cùng cách chấm | Đổi luật NBC |
| Model như BG/NBD chọn khách đúng hơn 55,2% trên cùng cách chấm | Đổi luật NBT |
| Có nhật ký gửi tin và phản hồi | Mở lại bandit cho NBC và NBT |

## 6. Ba câu tự kiểm tra của M1

**Profile khác segment ở chỗ nào?** Profile mô tả một khách, segment mô tả một nhóm và coi mọi người trong nhóm như nhau. Ví dụ và số liệu ở [mục 2](#2-hồ-sơ-sở-thích-khác-gì-segment-và-gợi-ý).

**Collaborative filtering dựa trên giả định gì?** Khách từng mua giống nhau thì sau này cũng mua giống nhau. Nhóm kiểm tra thẳng trên dữ liệu: lấy các cặp khách từng mua chung món trong 8 tuần, rồi xem 28 ngày sau họ có mua trùng nhau không.

| Ngày chốt 28/7/2020 | Trong 1.000 món người này mua sau đó, người kia cũng mua |
|---|---|
| Hai khách bất kỳ | 1,0 món |
| Từng mua chung 1 món | 1,8 món |
| Từng mua chung 2 món | 2,7 món |
| Từng mua chung từ 3 món | 4,1 món |

Một phần là do ai cũng mua món bán chạy. So với hai khách chỉ chọn món theo độ bán chạy, nhóm từng mua chung từ 3 món trùng nhau gấp 1,92 lần.

Vậy giả định này đúng ở H&M, và cả bốn ngày chốt đều như vậy. Nhưng 4 trên 1.000 là rất ít: hỏi vài khách giống mình thì chưa đủ, phải gộp rất nhiều khách mới ra được gợi ý.

**Cold start là gì, hướng nào giải quyết được?** Là lúc chưa có lịch sử để dựa vào. Có hai loại, và không nguồn nào lo được cả hai một mình:

| | Khách mới (8,6% số khách mua trong 28 ngày sau) | Món mới (11,4% số món họ mua) |
|---|---|---|
| Most-popular | Được | Không, vì món chưa có lượt bán |
| Hồ sơ theo luật, content-based | Không, vì hồ sơ còn trống | Được, vì món mới vẫn có nhóm hàng, màu, mô tả |
| CF | Không | Không |
| Hybrid | Được, nhờ nguồn hàng bán chạy | Chỉ khi có nguồn chọn món theo thuộc tính. Bản nhóm đề xuất **chưa có** |

Với khách mới, nhóm đã thử hai điều. Gợi ý hàng bán chạy theo tuổi trúng 4,97% khách, danh sách chung trúng 4,43%. Còn về kênh, 71,9% khách mới mua lần đầu qua online.

## 7. Tài liệu đã đọc

| Tài liệu | Nói gì | Nhóm lấy gì | Chỗ không áp được |
|---|---|---|---|
| Koren, Bell, Volinsky (2009), [Matrix Factorization Techniques for Recommender Systems](https://doi.org/10.1109/MC.2009.263) | CF thường chính xác hơn content-based nhưng không xử lý được khách mới và món mới. Lượt mua có thể thay cho điểm đánh giá, mua nhiều lần thì tin hơn. Sở thích và độ phổ biến đổi theo thời gian | Coi lượt mua là tín hiệu thích. Chỉ dùng CF khi đã có lịch sử | Kết quả đo trên điểm đánh giá phim Netflix. H&M không có điểm đánh giá, và hàng thời trang thay mới nhanh hơn phim nhiều |
| Covington, Adams, Sargin (2016), [Deep Neural Networks for YouTube Recommendations](https://research.google/pubs/deep-neural-networks-for-youtube-recommendations/) | Chia hai tầng: từ hàng triệu video lọc còn vài trăm, rồi mới xếp hạng. Nên cho model học cách đoán hành động **tiếp theo**, vì giấu ngẫu nhiên một món trong lịch sử sẽ để lộ thông tin tương lai. Số đo trên dữ liệu cũ chỉ để dò hướng, quyết định cuối dựa vào A/B test | Cách chia hai tầng cho NBP, sang M4 sẽ đo riêng từng tầng: Recall@K cho tầng gom món, MAP@12 cho danh sách cuối. Chấm bằng ngày chốt cũng cùng ý: chỉ nhìn quá khứ, đoán phần sau | Mạng nơ-ron của họ cần lượng dữ liệu và máy móc mà nhóm không có |
| Fader, Hardie, Lee (2005), ["Counting Your Customers" the Easy Way](https://doi.org/10.1287/mksc.1040.0098) | Model BG/NBD dự báo số lần mua sắp tới, chỉ cần biết khách mua mấy lần, lần cuối khi nào và đã theo dõi khách bao lâu. Model coi mỗi khách mua ngẫu nhiên quanh một mức riêng, cho tới lúc ngừng mua | Hai thông tin chính cho NBT: mua mấy lần, lần cuối khi nào. Đây là model đầu tiên nên thử ở M4 | Bản gốc không có mùa vụ và khuyến mãi, và giả định cách tiếp thị sắp tới vẫn như cũ |
| Li, Chu, Langford, Schapire (2010), [A Contextual-Bandit Approach to Personalized News Article Recommendation](https://arxiv.org/abs/1003.0146) | Bandit chọn bài báo cho từng người đọc, được nhiều lượt bấm hơn 12,5% so với bandit không biết gì về người đọc. Muốn chấm lại trên dữ liệu cũ thì phải có nhật ký chọn bài **ngẫu nhiên** kèm phản hồi | Danh sách thứ cần ghi lại nếu sau này làm NBC, NBT thật: gửi gì, cho ai, chọn thế nào, khách phản hồi ra sao | H&M không có nhật ký này |

## 8. Hạn chế

- Đoán đúng ai sẽ mua chưa có nghĩa là nhắn cho họ thì bán được thêm. Nhiều người trong nhóm 55,2% đằng nào cũng mua. Muốn biết phải thử trên khách thật (A/B test).
- NBP chưa gợi ý được món mới, trong khi 11,4% món khách mua tiếp là món mới. Có thể thêm nguồn chọn món theo nhóm hàng, màu, mô tả. Khó ở chỗ bảng `articles` không ghi ngày lên kệ, nên dữ liệu này không cho biết món nào sắp bán.
- NBC ở đây đoán kênh **mua**, chưa phải kênh **liên lạc**. Email và push nằm ngoài dữ liệu.
- Dữ liệu gồm cả những món sau đó bị trả lại, và không có cột đánh dấu.
- Bản CF ở đây chỉ là đếm, chưa phải ALS. Trọng số khi ghép mới thử vài số trên chính bốn ngày chốt này, nên 7,63% có thể cao hơn lúc dùng thật một chút. BG/NBD, bandit và LLM thì chưa chạy, mới đọc và cân nhắc.
- Nhóm chạy trên toàn bộ 31,8 triệu dòng, không lấy mẫu. Riêng bảng ghép nguồn cho NBP chấm trên 1/4 số khách, phép thử giả định CF dùng 1/8 số khách.

## 9. M2 nhận gì từ bản này

**Các thuộc tính hồ sơ phải có**, vì đã thấy có ích khi thử:

| Chiều | Thuộc tính | Căn cứ |
|---|---|---|
| Cái gì | Tỷ trọng theo nhóm hàng, nhánh hàng, màu | Khi xếp hạng theo hồ sơ, bỏ nhóm hàng thì tỷ lệ trúng của NBP giảm 0,59 điểm. Bỏ nhánh hàng hay màu chỉ giảm 0,2 đến 0,3 điểm |
| Giá nào | Tỷ trọng mức giá so với món cùng loại | Bỏ mức giá thì giảm khoảng 0,2 điểm |
| Ở đâu | Số ngày mua online, số ngày mua ở cửa hàng, kênh của lần cuối | Đếm theo **ngày** đoán đúng 75,8%, đếm theo món thì 74,2% |
| Khi nào | Số ngày mua trong 180 ngày gần nhất, ngày mua cuối | Chọn khách đúng 55,2%. Chỉ dùng ngày mua cuối thì 42,5%. Mốc 180 ngày là tạm: đếm trên toàn bộ lịch sử cũng được 54,9%, hai ngày chốt còn nhỉnh hơn |

Đề bài còn nhắc loại món, độ nhạy giá, mùa và ngày trong tuần. Phát thì thấy kênh còn tuỳ loại hàng: giày 85,14% mua online, tất và quần tất chỉ 34,80%. Bản này chưa thử những thứ đó, nên khi làm M2 cần xem chúng có phân biệt được khách với nhau không rồi mới quyết định.

**Quy ước đang dùng hoặc đề nghị dùng:**

- Tính hồ sơ chỉ bằng giao dịch tới hết ngày chốt. Khoảng 29/7 đến 25/8/2020 dùng để thử, từ 26/8/2020 để dành cho lần chấm cuối.
- Hai dòng giống hệt nhau là mua hai cái, không xoá.
- Giữ tỷ trọng, không chỉ giữ một nhãn "thích nhất".
- Khách chưa mua lần nào vẫn có một dòng trong bảng hồ sơ, các cột sở thích để trống chứ không điền 0.

**Câu còn phải thống nhất:**

- Hồ sơ tính trên toàn bộ lịch sử hay chỉ phần gần đây? Có thể mỗi chiều một khác.
- Khách có hai nhóm hàng bằng nhau thì ghi thế nào?
- Khách mới có 1 đến 4 lượt mua thì tin hồ sơ tới mức nào?

## Nguồn số liệu

| Số | Lấy từ |
|---|---|
| NBP: 4,92%, 5,19%, 5,99%, bốn ngày chốt, khách mới 4,97% và 4,43% | [kiem_chung_nbp_huy.ipynb](../notebooks/kiem_chung_nbp_huy.ipynb), bước 10 |
| NBP: bỏ từng thuộc tính, 4,03% khi chỉ gợi ý nhóm hay mua | cùng notebook, bước 11 |
| NBP: tối đa 29,6% với 200 món bán chạy | cùng notebook, bước 12 |
| 27 trong 100 món còn bán chạy sau 4 tuần, khách ví dụ | [eda_nbp_huy.ipynb](../notebooks/eda_nbp_huy.ipynb), bước 3 và 5 |
| CF, ghép nguồn cho NBP, NBC, NBT, khách mới, món mới | [m1_bang_chung.ipynb](../notebooks/m1_bang_chung.ipynb), bước 2 đến 8 |
| Kênh theo loại hàng | Slide NBC của Phát, đã đếm lại trên dữ liệu gốc |
| Càng lâu chưa mua thì càng ít mua tiếp, là lý do dùng ngày mua cuối cho NBT | [eda_duy.ipynb](../notebooks/eda_duy.ipynb) |
| 9 ô theo thói quen mua, nhịp riêng khi tính cả khách quá hẹn, 180 ngày so với toàn bộ lịch sử, tách khách có và không có món từ CF | Tính thêm bằng DuckDB lúc review ngày 28/12/2026, hai lần độc lập ra cùng số. Chưa có trong notebook, M2 và M4 sẽ làm lại bằng PySpark |
