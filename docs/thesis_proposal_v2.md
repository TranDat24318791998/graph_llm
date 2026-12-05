# Đề cương luận văn thạc sĩ: Biểu diễn đồ thị nào giúp mô hình ngôn ngữ lớn trả lời câu hỏi tốt nhất?

Dec 1, 2026 · @Tran Phan Quoc Dat · Bản 2

Luận văn so sánh có kiểm soát năm cách đưa một đồ thị mạng lưới đường cho mô hình ngôn ngữ lớn (LLM) để trả lời câu hỏi tiếng Việt, rồi đề xuất một phương pháp chọn cách biểu diễn theo từng câu hỏi.

| Mục | Nội dung |
| --- | --- |
| Tên đề tài (tiếng Việt) | So sánh có kiểm soát các cách biểu diễn đồ thị cho hệ hỏi–đáp dựa trên mô hình ngôn ngữ lớn: nghiên cứu trên đồ thị mạng lưới đường đô thị |
| Tên đề tài (tiếng Anh) | Which Graph Representation Helps LLMs Answer Best? A Controlled Comparison of Graph Representations for LLM-based Question Answering on Urban Road Networks |
| Học viên | Trần Phan Quốc Đạt |
| Mã số học viên | 2470077 |
| Ngành | Khoa học Máy tính |
| Giảng viên hướng dẫn | (điền tên giảng viên hướng dẫn) |

## 1. Giới thiệu đề tài

### 1.1 Bối cảnh

Sinh văn bản tăng cường truy xuất (Retrieval-Augmented Generation, RAG) bổ sung tri thức bên ngoài cho mô hình ngôn ngữ lớn (LLM) tại thời điểm trả lời \[51\]. Ở dạng chuẩn, tài liệu được chia thành đoạn, mã hóa thành vector, và các đoạn gần câu hỏi nhất được đưa vào đầu vào của LLM.

Graph RAG mở rộng ý tưởng này bằng cách tổ chức tri thức thành đồ thị gồm thực thể và quan hệ, để việc truy xuất có thể đi theo liên kết giữa các thông tin \[52\]. Các hệ thống tiêu biểu như LightRAG \[12\] và HippoRAG 2 \[13\] dùng LLM để tự dựng đồ thị từ văn bản. Các hướng khác lấy một phần của đồ thị có sẵn \[7, 39\], hoặc để LLM viết truy vấn trên cơ sở dữ liệu đồ thị \[11\].

Nhiều nguồn tri thức thực tế vốn đã là đồ thị: mạng lưới đường, đồ thị tri thức, mạng trích dẫn. Câu hỏi đặt ra là nên đưa đồ thị đó cho LLM dưới dạng nào.

### 1.2 Lý do chọn đề tài

Các kết quả đã công bố cho thấy việc đưa đồ thị vào có giúp LLM trả lời tốt hơn hay không phụ thuộc vào ít nhất ba yếu tố.

- **Dạng câu hỏi.** Trên GraphRAG-Bench, RAG thông thường ngang hoặc hơn Graph RAG ở câu hỏi tra cứu, còn Graph RAG hơn ở câu hỏi suy luận phức tạp và tóm tắt \[1\]. Han và cộng sự có kết luận tương tự \[2\].
- **Đồ thị lấy từ đâu và được đưa vào thế nào.** Chen và cộng sự so sánh chín cấu hình trên một cơ sở tri thức y sinh. Cấu hình đơn giản nhất, ghép các quan hệ trực tiếp vào văn bản mô tả thực thể, đạt kết quả cao nhất (Hit@1 0,6972). Cấu hình chỉ dùng đồ thị đạt 0,1376. Đồ thị do LLM tự trích từ văn bản còn thấp hơn RAG thông thường (0,5596 so với 0,6147) \[4\].
- **Cách viết đồ thị thành văn bản.** Ngay cả khi đưa toàn bộ đồ thị vào đầu vào, riêng cách viết đồ thị thành chữ đã làm độ chính xác thay đổi từ 4,8% đến 61,8% tùy nhiệm vụ \[5\].

Ba yếu tố này mới được khảo sát riêng rẽ. Mỗi nghiên cứu dùng một bộ dữ liệu riêng và chỉ so sánh vài cách, nên các kết quả không ghép lại được thành một câu trả lời chung cho câu hỏi: với một đồ thị cho trước và một dạng câu hỏi cho trước, nên đưa đồ thị cho LLM theo cách nào.

Việc tìm nguyên nhân khi LLM trả lời sai cũng mới dừng ở mức tổng thể. GraphRAG-Bench chấm riêng khâu truy xuất và khâu sinh câu trả lời \[1\]. Chen và cộng sự cho thấy hai khâu này không đi cùng nhau: khi mở rộng truy xuất, tỉ lệ thông tin đúng có mặt trong đầu vào tăng từ 77,5% lên 83,5%, nhưng tỉ lệ LLM chọn đúng vẫn chỉ 45–48% \[4\]. Liu và cộng sự ghi nhận LLM dùng kém thông tin nằm giữa một đầu vào dài \[16\]. Các phân tích này chưa được tách theo dạng câu hỏi và theo từng cách đưa đồ thị vào.

Luận văn xét cả ba yếu tố trên cùng một nguồn tri thức, và phân tích nguyên nhân lỗi theo từng dạng câu hỏi.

### 1.3 Vì sao chọn đồ thị mạng lưới đường

Mạng lưới đường đô thị phù hợp để làm thí nghiệm cho câu hỏi trên, đồng thời gắn đề tài với lĩnh vực giao thông, vì ba lý do.

1. **Có sẵn một đồ thị để làm mốc.** Thư viện OSMnx tải mạng đường từ OpenStreetMap thành đồ thị có hướng, kèm thuộc tính như tên đường, chiều dài, chiều lưu thông và cấp đường \[15\]. Luận văn gọi đồ thị này là *đồ thị chuẩn*. Nó vừa là nguồn tri thức, vừa là mốc để kiểm tra từng bước của hệ thống.
2. **Đáp án kiểm chứng được.** Đáp án của mọi câu hỏi tính được bằng mã: tra thuộc tính, duyệt các đường kề, tìm đường đi ngắn nhất \[53\] hoặc đếm. MapQA đã sinh câu hỏi và đáp án từ OpenStreetMap theo cách này \[9\].
3. **Bài toán có thật và còn khó.** MapEval là bộ 700 câu trắc nghiệm tiếng Anh về bản đồ ở 180 thành phố, dùng để chấm các mô hình nền tảng. Trên bộ này, không mô hình nào vượt 67% độ chính xác và mọi mô hình kém con người hơn 20%; câu hỏi về khoảng cách, phương hướng và lộ trình là nhóm khó nhất \[8\]. MapEval chấm mô hình, không so sánh các cách đưa đồ thị vào như luận văn.

### 1.4 Phát biểu bài toán

Cho một đồ thị mạng lưới đường G và một tập câu hỏi tiếng Việt Q có đáp án tính được từ G. Luận văn giữ nguyên tri thức (G) và LLM trả lời, chỉ thay đổi cách đưa G cho LLM, để xác định:

- cách nào cho độ chính xác cao nhất với từng dạng câu hỏi, và với chi phí bao nhiêu;
- khi trả lời sai thì lỗi phát sinh ở khâu nào.

Từ các kết quả đó, luận văn đề xuất một phương pháp chọn cách đưa đồ thị vào theo từng câu hỏi.

### 1.5 Thuật ngữ và ký hiệu

Phần này giới thiệu ngắn các ký hiệu dùng xuyên suốt đề cương. Mô tả đầy đủ nằm ở mục 6.

**Năm cách đưa đồ thị cho LLM** (gọi chung là *cách biểu diễn*):

| Mã | Tên | LLM nhận được gì |
| --- | --- | --- |
| M0 | Không truy xuất | Chỉ câu hỏi |
| M1 | Văn bản | Các đoạn văn mô tả đường, sinh từ đồ thị chuẩn |
| M2 | Đồ thị do LLM tự dựng | Đồ thị mà một hệ Graph RAG dựng lại từ văn bản của M1 |
| M3 | Đồ thị con | Một phần của đồ thị chuẩn, viết thành chữ |
| M4 | Công cụ | Kết quả của các hàm hoặc truy vấn mà LLM gọi trên đồ thị chuẩn |

**Năm dạng câu hỏi**, xếp theo độ khó tăng dần:

| Mã | Tên | Ví dụ |
| --- | --- | --- |
| L1 | Thuộc tính | "Đường Pasteur có phải đường một chiều không?" |
| L2 | Kề cận | "Những đường nào giao với đường Lê Lợi?" |
| L3 | Nhiều bước, có hướng | "Đi dọc Nguyễn Huệ về phía sông, giao lộ thứ hai là với đường nào?" |
| L4 | Lộ trình | "Lộ trình hợp lệ ngắn nhất từ giao lộ A đến giao lộ B là gì?" |
| L5 | Tổng hợp trên một khu vực nêu tên | "Phường X có bao nhiêu đường một chiều?" (X là tên một khu vực cụ thể) |

**Thuật ngữ:**

| Thuật ngữ | Nghĩa trong đề cương |
| --- | --- |
| Đồ thị chuẩn | Đồ thị mạng đường lấy từ OpenStreetMap. Là nguồn tri thức chung và là mốc để đo |
| Sự kiện (fact) | Một khẳng định đơn lẻ đọc được từ đồ thị chuẩn, ví dụ "Pasteur là đường một chiều" hoặc "Lê Lợi giao với Pasteur" |
| Thông tin cần thiết | Tập các sự kiện cần có để trả lời một câu hỏi. Tập này được biết chính xác vì câu hỏi được sinh từ đồ thị |
| Prompt, ngữ cảnh | Prompt là toàn bộ đầu vào gửi cho LLM. Ngữ cảnh là phần prompt chứa thông tin truy xuất được |
| Token | Đơn vị văn bản mà LLM xử lý; dùng để đo độ dài prompt và chi phí |
| Template | Mẫu câu có chỗ trống, dùng để sinh câu hỏi hoặc đoạn mô tả hàng loạt |
| Agent | Cấu hình trong đó LLM tự quyết định gọi công cụ nào, qua nhiều bước |
| Hit@1 | Tỉ lệ câu hỏi mà đáp án xếp đầu của hệ thống là đáp án đúng |
| Cận trên lý tưởng (oracle) | Cấu hình được cho sẵn thông tin mà hệ thống thật không có, dùng để biết mức tốt nhất có thể đạt |
| Thí nghiệm bóc tách (ablation) | Thí nghiệm thay đổi một thành phần để đo ảnh hưởng của riêng thành phần đó |

## 2. Mục tiêu, câu hỏi nghiên cứu, đối tượng và phạm vi

### 2.1 Mục tiêu tổng quát

Xác định bằng thực nghiệm có kiểm soát cách biểu diễn đồ thị nào giúp LLM trả lời tốt nhất với từng dạng câu hỏi trên đồ thị mạng lưới đường. Từ kết quả đó, đề xuất một phương pháp đạt độ chính xác cao hơn hoặc chi phí thấp hơn cách biểu diễn đơn lẻ tốt nhất.

### 2.2 Mục tiêu cụ thể

1. Xây dựng đồ thị chuẩn: mạng lưới đường của một khu vực TP.HCM, lấy từ OpenStreetMap.
2. Xây dựng bộ câu hỏi tiếng Việt gồm năm dạng. Mỗi câu có đáp án và thông tin cần thiết được tính từ đồ thị chuẩn.
3. Cài đặt năm cách biểu diễn M0–M4 trên cùng một nguồn tri thức và so sánh trong cùng điều kiện.
4. Xác định lỗi phát sinh ở khâu nào, và đo mức thông tin bị mất hoặc sai lệch khi LLM tự dựng đồ thị.
5. Đề xuất và đánh giá một phương pháp chọn cách biểu diễn theo từng câu hỏi.

### 2.3 Câu hỏi nghiên cứu và giả thuyết

Luận văn trả lời bốn câu hỏi nghiên cứu (RQ). Mỗi câu hỏi có một giả thuyết (H). Giả thuyết là dự đoán cần kiểm định, không phải kết quả; một giả thuyết bị bác bỏ vẫn là một phát hiện có giá trị.

**RQ1. Với mỗi dạng câu hỏi, cách biểu diễn nào cho độ chính xác cao nhất, và với chi phí bao nhiêu?**

- *Giả thuyết H1:* Ở câu tra cứu đơn giản (L1), văn bản (M1) cho kết quả ngang với các cách dùng đồ thị. Khi câu hỏi cần nhiều bước hoặc cần tính toán (L4, L5), các cách dùng trực tiếp đồ thị chuẩn (M3, M4) cho kết quả cao hơn.
- *Cơ sở:* RAG ngang hoặc hơn Graph RAG ở tra cứu, Graph RAG hơn ở suy luận \[1, 2\]; truy xuất văn bản kém ở câu cần tính toán \[9\].
- *Trả lời bằng:* thí nghiệm chính và các thí nghiệm bóc tách A3, A4 (mục 7).

**RQ2. Khi trả lời sai, nguyên nhân là không lấy được thông tin cần thiết, hay LLM đã có thông tin mà không dùng được?**

- *Giả thuyết H2:* Câu hỏi càng khó, tỉ lệ lỗi "có thông tin mà không dùng được" càng lớn; lấy thêm thông tin không cải thiện kết quả tương ứng.
- *Cơ sở:* truy xuất được nhiều hơn nhưng LLM không trả lời tốt hơn \[4\]; LLM dùng kém thông tin ở giữa một đầu vào dài \[16\].
- *Trả lời bằng:* thí nghiệm bóc tách A1.

**RQ3. Khi LLM tự dựng đồ thị từ văn bản (M2), các sự kiện cần để trả lời câu hỏi được giữ đúng, bị mất, hay bị sai lệch? Việc mất hoặc sai lệch đó gây ra bao nhiêu lỗi trả lời?**

- *Giả thuyết H3:* Đồ thị do LLM dựng làm mất hoặc sai lệch một phần sự kiện, nhất là chiều của đường một chiều. Các câu hỏi phụ thuộc vào những sự kiện đó có độ chính xác thấp hơn rõ rệt.
- *Cơ sở:* đồ thị do LLM tự trích cho kết quả thấp hơn RAG văn bản \[4\]; khi so với đồ thị do người gán nhãn, LLM trích đúng thực thể (F1 74–84%) nhưng trích quan hệ kém hơn nhiều (F1 4–40%) \[49\].
- *Trả lời bằng:* thí nghiệm bóc tách A2.

**RQ4. Có thể thiết kế một phương pháp chính xác hơn hoặc rẻ hơn cách biểu diễn đơn lẻ tốt nhất không?**

- *Giả thuyết H4:* Chọn cách biểu diễn theo từng câu hỏi đạt độ chính xác không thấp hơn cách đơn lẻ tốt nhất, với chi phí trung bình thấp hơn.
- *Cơ sở:* không kiểu truy xuất nào tốt nhất ở mọi câu hỏi \[31\]; chọn kiểu truy xuất theo câu hỏi giảm được chi phí mà giữ độ chính xác \[29, 30\].
- *Trả lời bằng:* thí nghiệm cho phương pháp đề xuất (mục 7.3).

**Ghi chú về RQ3.** Các hệ Graph RAG thông thường chỉ có văn bản, nên không có gì để đối chiếu đồ thị mà chúng dựng ra. Luận văn ở vào tình huống khác: văn bản của M1 được sinh từ đồ thị chuẩn, rồi M2 dựng lại đồ thị từ văn bản đó. Nhờ vậy có thể kiểm tra từng sự kiện. Nguyên tắc là: dù LLM dựng đồ thị theo cấu trúc nào, thông tin trong đó không được sai lệch so với nguồn. Mỗi sự kiện cần thiết được xếp vào một trong ba trạng thái:

- **Giữ đúng:** từ đồ thị của M2 suy ra được đúng sự kiện đó.
- **Mất:** sự kiện không còn trong đồ thị của M2.
- **Sai lệch:** đồ thị của M2 nói khác nguồn, ví dụ đảo chiều một đường một chiều.

Cách đo này không yêu cầu đồ thị của M2 có cùng cấu trúc với đồ thị chuẩn. Việc đồ thị của M2 có *dùng được* hay không đã được đo bằng độ chính xác trả lời của M2 ở RQ1. RQ3 giải thích *vì sao* M2 trả lời sai.

### 2.4 Đối tượng nghiên cứu

- Các cách biểu diễn và truy xuất đồ thị cho LLM: văn bản, đồ thị do LLM tự dựng, đồ thị con của đồ thị chuẩn, và công cụ gọi trên đồ thị chuẩn.
- Các LLM mã nguồn mở chạy trên máy của học viên.
- Đồ thị mạng lưới đường đô thị và các câu hỏi tiếng Việt trên đồ thị đó.

### 2.5 Phạm vi và giới hạn

Các mục ghi "dự kiến" sẽ được chốt trong quá trình thực hiện.

- **Dữ liệu:** mạng đường chính của nhiều khu vực thuộc TP.HCM. Đường nhánh, đường nội bộ và hẻm không được dùng, vì dữ liệu OpenStreetMap ở các cấp đường này chưa đủ tin cậy (theo khảo sát của học viên; số liệu sẽ được báo cáo ở giai đoạn 1). Số khu vực được chọn theo kích thước đồ thị (mục 6.1). Dữ liệu là tĩnh: luận văn không xét giao thông theo thời gian thực như kẹt xe hay sự cố.
- **Độ đúng so với thực tế:** đáp án đúng theo OpenStreetMap. Để biết đồ thị lệch thực tế bao nhiêu, luận văn đối chiếu một mẫu khoảng 100–200 đoạn đường (chiều lưu thông và giao cắt) với một nguồn độc lập và báo cáo tỉ lệ khớp (dự kiến). Phép so sánh giữa năm cách biểu diễn không phụ thuộc tỉ lệ này vì cả năm dùng chung một nguồn; giá trị thực tiễn của kết quả thì có phụ thuộc.
- **Văn bản của M1:** được sinh từ template nên đều đặn hơn tài liệu thật. LLM có thể trích đồ thị từ văn bản như vậy dễ hơn từ tài liệu thật, nên kết quả của M2 cần được hiểu là trong điều kiện thuận lợi.
- **Câu hỏi:** phần lớn sinh từ template rồi được LLM viết lại; một phần do người viết; toàn bộ được người rà soát (mục 6.3).
- **Mô hình:** 2–3 LLM mã nguồn mở, do giới hạn tài nguyên tính toán (dự kiến).
- **Khả năng khái quát:** kết luận được thiết lập trên đồ thị mạng đường. Luận văn không khẳng định kết quả giữ nguyên cho các loại đồ thị khác như đồ thị tri thức lớn. Để kiểm tra kết quả có lặp lại trên một đồ thị đường khác hay không, luận văn dự kiến chạy lại bản rút gọn của thí nghiệm chính trên một thành phố thứ hai (thí nghiệm tùy chọn A5, mục 7.2).

## 3. Ý nghĩa khoa học và thực tiễn

### 3.1 Ý nghĩa khoa học

- **Một phép so sánh có kiểm soát.** Năm cách biểu diễn được so sánh trên cùng một đồ thị và cùng một bộ câu hỏi chia theo dạng. Các đánh giá hiện có so sánh từng nhóm phương pháp trên những bộ dữ liệu khác nhau \[1, 2, 4, 5, 9\], nên kết quả của chúng không ghép được thành một bảng chung.
- **Xác định nguyên nhân lỗi theo từng dạng câu hỏi.** Hai nghiên cứu gần nhất đã tách được một phần: GraphRAG-Bench chấm riêng khâu truy xuất và khâu sinh câu trả lời \[1\]; Chen và cộng sự tách tỉ lệ thông tin có trong ngữ cảnh khỏi tỉ lệ LLM chọn đúng \[4\]. Luận văn làm việc này cho từng dạng câu hỏi và từng cách biểu diễn. Điều đó khả thi vì với mỗi câu hỏi, luận văn biết chính xác những sự kiện nào cần để trả lời.
- **Đo việc LLM có giữ đúng thông tin khi tự dựng đồ thị hay không.** Văn bản đầu vào của M2 được sinh từ đồ thị chuẩn, nên mọi sự kiện trong văn bản đều có trong đồ thị chuẩn và kiểm tra được từng sự kiện một. Các công trình đo việc trích đồ thị từ văn bản nêu hạn chế là đồ thị dùng để đối chiếu của họ bị thiếu hoặc không đáng tin cậy \[48, 49\]; thiết kế của luận văn tránh được hạn chế này.
- **Một phương pháp chọn cách biểu diễn theo câu hỏi.** Phương pháp có đưa công cụ tính toán trên đồ thị vào tập lựa chọn, và được đánh giá trên câu hỏi tìm đường và câu hỏi tổng hợp.

### 3.2 Ý nghĩa thực tiễn

- **Hướng dẫn lựa chọn cho người xây hệ thống.** Bảng độ chính xác và chi phí theo từng dạng câu hỏi cho biết khi nào văn bản là đủ, khi nào cần đồ thị, và khi nào nên giao phần tính toán cho công cụ.
- **Bộ câu hỏi tiếng Việt về mạng lưới đường.** Đáp án được tính từ đồ thị. Câu hỏi kết hợp câu sinh từ template với câu do người viết, và toàn bộ được người rà soát (mục 6.3). Quy trình sinh lặp lại được cho thành phố khác. Tài nguyên xử lý ngôn ngữ tiếng Việt về giao thông hiện tập trung vào luật và biển báo, ví dụ VLSP 2025 MLQA-TSR \[14\].
- **Gắn với bài toán giao thông.** Câu hỏi về khoảng cách, hướng và lộ trình là nhóm khó nhất với các mô hình nền tảng trên MapEval \[8\]. Kết quả của luận văn áp dụng trực tiếp cho trợ lý hỏi–đáp về đường sá đô thị.

## 4. Tổng quan tình hình nghiên cứu và khoảng trống

Phần này thuật lại nội dung các công trình trước, có ghi rõ công trình nào chưa công bố chính thức. Cụm "chưa tìm thấy" có nghĩa là chưa tìm thấy trong phạm vi đã khảo sát (2023–2026; arXiv, ACL Anthology, NeurIPS, ICLR, ICML, VLDB), không có nghĩa là công trình như vậy không tồn tại.

Trong các bảng, cột "Nơi công bố" chỉ ghi hội nghị hoặc tạp chí có phản biện. Bài mới có trên arXiv được ghi là "Chưa công bố chính thức".

### 4.1 So sánh Graph RAG với RAG thông thường

| Công trình | Nơi công bố | Dữ liệu và cách làm | Kết quả liên quan |
| --- | --- | --- | --- |
| GraphRAG-Bench (Xiang và cs.) \[1\] | ICLR 2026 | Hướng dẫn y khoa và tiểu thuyết; nhiệm vụ từ tra cứu đến sinh sáng tạo | RAG ngang hoặc hơn Graph RAG ở tra cứu; Graph RAG hơn ở suy luận phức tạp và tóm tắt. Chấm riêng khâu dựng đồ thị, truy xuất và sinh câu trả lời |
| RAG vs. GraphRAG (Han và cs.) \[2\] | Chưa công bố chính thức (arXiv 2025) | Một quy trình đánh giá thống nhất trên các bộ hỏi–đáp và tóm tắt | RAG tốt hơn ở câu một bước và câu cần chi tiết; Graph RAG tốt hơn ở câu cần suy luận. Phân tích thiên lệch khi dùng LLM để chấm điểm |
| Zhou và cs. \[3\] | PVLDB 2025 | 12 phương pháp RAG dựa trên đồ thị, đặt trong một khung bốn giai đoạn | So sánh có kiểm soát theo từng thành phần |
| Is GraphRAG Needed? (Chen và cs.) \[4\] | GEM Workshop @ ACL 2026 | STaRK-Prime: văn bản mô tả thực thể và đồ thị tri thức y sinh PrimeKG; 9 cấu hình | Xem bảng số liệu bên dưới |

**Số liệu của Chen và cộng sự.** Bảng dưới chép từ Bảng 1 của \[4\]. Dữ liệu là STaRK-Prime (khoảng 129 nghìn thực thể, 8,1 triệu quan hệ); LLM là Claude 3.7 Sonnet; Hit@1 tính sau bước LLM chọn đáp án.

| Cấu hình | LLM nhận được gì | Hit@1 |
| --- | --- | --- |
| S1 | Văn bản mô tả thực thể | 0,6147 |
| S2 | Văn bản kèm các quan hệ trực tiếp của thực thể | 0,6972 |
| S3 | Chỉ đồ thị có sẵn (tối đa 100 đường đi) | 0,1376 |
| S4 | Đồ thị do LLM tự trích từ văn bản | 0,5596 |
| S5 | Kết hợp văn bản và đồ thị có sẵn (bốn biến thể) | 0,6147–0,6514 |
| S6 | Quy trình nhiều bước cố định (ba biến thể) | 0,5963–0,6239 |
| S7 | Agent, dùng các bước trên làm công cụ | 0,6514 |
| S8 | Agent chỉ có công cụ truy xuất tài liệu | 0,6881 |
| S9 | Agent có thêm công cụ truy xuất đồ thị có sẵn | 0,6055 |

Hai điểm đáng chú ý. Thứ nhất, cấu hình đơn giản S2 cho kết quả cao nhất, còn cấu hình chỉ dùng đồ thị (S3) thấp nhất. Thứ hai, theo Bảng 4 của \[4\], khi tăng giới hạn truy xuất đồ thị từ 100 đường đi và 5 đồ thị con lên 500 đường đi và 20 đồ thị con, tỉ lệ thực thể đúng có trong ngữ cảnh tăng từ 77,5% lên 83,5%, nhưng tỉ lệ thực thể đúng trong câu trả lời của LLM chỉ nằm trong khoảng 45,4–48,2%. Liu và cộng sự cũng ghi nhận LLM dùng kém thông tin nằm giữa một đầu vào dài \[16\].

Các nghiên cứu trong mục này dùng những kho văn bản khác nhau, và cách chia dạng câu hỏi cũng khác nhau giữa các nghiên cứu.

### 4.2 LLM suy luận trên đồ thị viết thành văn bản

- **Talk like a Graph** (ICLR 2024) khảo sát có hệ thống các cách viết đồ thị thành văn bản. Riêng lựa chọn cách viết làm độ chính xác thay đổi 4,8–61,8% tùy nhiệm vụ \[5\].
- **NLGraph** (NeurIPS 2023) gồm 29.370 bài toán đồ thị mô tả bằng ngôn ngữ tự nhiên, thuộc 8 nhiệm vụ, từ kiểm tra liên thông đến tìm đường đi ngắn nhất. LLM làm được nhiệm vụ đơn giản; lợi ích của các kỹ thuật viết prompt nâng cao giảm khi bài toán phức tạp hơn \[6\].
- **G-Retriever** (NeurIPS 2024) chọn một đồ thị con liên quan đến câu hỏi bằng cách giải bài toán Prize-Collecting Steiner Tree, nhờ đó làm việc được với đồ thị lớn hơn giới hạn đầu vào của LLM \[7\].
- **SubgraphRAG** (ICLR 2025) chấm điểm từng bộ ba (thực thể, quan hệ, thực thể) bằng một mạng nơ-ron nhỏ; kích thước đồ thị con điều chỉnh được theo câu hỏi và LLM \[39\].
- **Yamada và cộng sự** (TMLR 2024) đánh giá khả năng hiểu không gian của LLM qua các bài điều hướng mô tả bằng văn bản \[54\].

&#91;5\] và \[6\] dùng đồ thị nhân tạo nhỏ, đặt vừa trong prompt, nên không có bài toán truy xuất. \[7\] và \[39\] được đánh giá chủ yếu trên đồ thị tri thức tổng quát (các bộ WebQSP và CWQ).

### 4.3 Hỏi–đáp trên bản đồ và dữ liệu không gian địa lý

| Công trình | Nơi công bố | Dữ liệu | Kết quả hoặc phương pháp liên quan |
| --- | --- | --- | --- |
| MapEval (Dihan và cs.) \[8\] | ICML 2025 | 700 câu trắc nghiệm, 180 thành phố | Không mô hình nào vượt 67%; mọi mô hình thấp hơn người trên 20%. Khoảng cách, hướng và lộ trình là nhóm khó nhất |
| MapQA (Li và cs.) \[9\] | Chưa công bố chính thức (arXiv 2025) | 3.154 cặp hỏi–đáp sinh từ OpenStreetMap bằng template; 9 dạng câu hỏi | Truy xuất văn bản kém ở câu cần tính toán. Để LLM viết truy vấn SQL thì làm được câu một bước, kém ở câu nhiều bước. Đáp án khoảng cách được tính là đúng nếu lệch dưới 100 m |
| MapReason-OSM (Venkatanarayanan, Isaac) \[10\] | Chưa công bố chính thức (arXiv 2026) | Ảnh bản đồ OpenStreetMap, kèm một đồ thị đường ẩn để chấm | Câu trả lời được chấm theo ba tiêu chí: hợp lệ, đúng luật, tối ưu |
| MapVerse (Bhat và cs.) \[17\] | WACV 2026 | 11.837 cặp hỏi–đáp do người viết trên 1.025 bản đồ | Nêu hạn chế của các bộ đánh giá dựa nhiều vào nội dung do máy sinh |
| GeoQuestions1089 (Kefalidis và cs.) \[55\] | ISWC 2023 | 1.089 câu hỏi không gian địa lý trên đồ thị tri thức | Bộ đánh giá cho các hệ hỏi–đáp không gian địa lý |
| Spatial-RAG (Yu và cs.) \[56\] | Findings of ACL 2026 | Câu hỏi không gian địa lý thực tế | Kết hợp truy xuất theo vị trí với truy xuất theo nghĩa |
| Moratz và cs. \[50\] | Chưa công bố chính thức (arXiv 2025) | Mạng đường OpenStreetMap của Hamburg và Münster | Graph RAG với quan hệ không gian định tính. Tỉ lệ chỉ đường thành công tăng từ 0% lên 62,5% trên 240 lần thử; kém hơn ở lộ trình dài |

Các bộ đánh giá này bằng tiếng Anh. Chúng chấm mô hình, hoặc thử một đến hai hướng tiếp cận; chưa so sánh các cách biểu diễn đồ thị trong cùng điều kiện.

### 4.4 Truy vấn đồ thị bằng ngôn ngữ truy vấn

- **CypherBench** (ACL 2025) cung cấp 11 đồ thị lớn và hơn 10.000 câu hỏi, gồm câu hỏi toàn cục, nhiều bước, thời gian và tổng hợp. LLM trả lời bằng cách viết truy vấn Cypher \[11\].
- **MapQA** thử để LLM viết truy vấn SQL trên dữ liệu OpenStreetMap \[9\].
- **BYOKG-RAG** (EMNLP 2025) kết hợp nhiều chiến lược truy xuất đồ thị, trong đó có chạy truy vấn Cypher, rồi gộp kết quả của tất cả chiến lược \[38\].
- **Chen và cộng sự** cho agent gọi một công cụ truy xuất đồ thị (cấu hình S9 ở mục 4.1). Công cụ này trả về đồ thị con. Kết quả thấp hơn agent chỉ có công cụ truy xuất tài liệu (0,6055 so với 0,6881) \[4\].

Chưa tìm thấy đánh giá cho công cụ thực hiện *tính toán* trên đồ thị, như tìm đường ngắn nhất hay đếm.

### 4.5 Chọn cách truy xuất theo câu hỏi

Nhóm công trình này không dùng một cách truy xuất cố định mà chọn theo từng câu hỏi (trong tiếng Anh gọi là *routing*; đề cương dùng từ *định tuyến*).

| Công trình | Nơi công bố | Cách làm | Dữ liệu đánh giá |
| --- | --- | --- | --- |
| Adaptive-RAG (Jeong và cs.) \[26\] | NAACL 2024 | Một mô hình nhỏ phân loại độ phức tạp của câu hỏi để chọn: không truy xuất, truy xuất một lần, hoặc nhiều lần. Nhãn huấn luyện lấy tự động từ kết quả chạy | Hỏi–đáp miền mở |
| Self-RAG (Asai và cs.) \[27\] | ICLR 2024 | Mô hình tự quyết định khi nào truy xuất và tự đánh giá đầu ra của mình | Hỏi–đáp và sinh văn bản miền mở |
| StructRAG (Li và cs.) \[28\] | ICLR 2025 | Chọn cấu trúc để tổ chức lại tài liệu theo câu hỏi: bảng, đồ thị, thuật toán, danh mục hoặc đoạn văn | Loong; Podcast Transcripts |
| R²Adapter \[29\] | Chưa công bố chính thức (arXiv 2026) | Bộ phân loại chọn giữa RAG và Graph RAG trước khi truy xuất; giảm tới 59% số lần dùng đồ thị | HotpotQA, 2WikiMultihopQA, MuSiQue |
| GraphRAG-Router (Fan và cs.) \[30\] | EMNLP 2026 | Chọn phương pháp Graph RAG và cỡ LLM cho từng câu hỏi, huấn luyện bằng học tăng cường; giảm khoảng 30% số lần dùng LLM lớn | NQ, PopQA, TriviaQA, HotpotQA, 2WikiMultiHopQA, MuSiQue |
| RAGRouter-Bench (Wang và cs.) \[31\] | Chưa công bố chính thức (arXiv 2026) | 7.727 câu hỏi để đánh giá việc chọn giữa năm kiểu: chỉ LLM, RAG, Graph RAG, RAG kết hợp, RAG lặp. Không kiểu nào tốt nhất ở mọi câu hỏi | MuSiQue, QuALITY, UltraDomain, GraphRAG-Bench |

Các công trình liên quan khác:

- FLARE \[32\] và DRAGIN \[33\] truy xuất thêm khi mô hình tỏ ra không chắc chắn.
- SkewRoute \[34\] chọn giữa LLM nhỏ và LLM lớn dựa trên phân bố điểm của kết quả truy xuất.
- RouteRAG \[35\] học cách chọn truy xuất văn bản, đồ thị, hoặc cả hai.
- HybGRAG \[36\] có một bước kiểm tra kết quả truy xuất và yêu cầu truy xuất lại nếu chưa đạt.
- A2RAG \[37\] tăng dần mức truy xuất, kèm kiểm tra câu trả lời.

Hạn chế do chính tác giả nêu: GraphRAG-Router chủ yếu được đánh giá trên hỏi–đáp dựa trên Wikipedia \[30\]; nhãn của R²Adapter gắn với một bộ truy xuất cụ thể \[29\]; SkewRoute mới được thử trên RAG dùng đồ thị tri thức \[34\].

Chưa tìm thấy công trình chọn giữa RAG văn bản, Graph RAG **và** công cụ tính toán trên đồ thị, trên cùng một nguồn tri thức. Gần nhất là cấu hình S9 của \[4\], trong đó agent tự chọn giữa công cụ truy xuất tài liệu và công cụ truy xuất đồ thị con; cấu hình này không có công cụ tính toán. Các đánh giá ở trên dùng hỏi–đáp trên Wikipedia, y khoa hoặc pháp lý; chưa tìm thấy đánh giá trên câu hỏi tìm đường hoặc tổng hợp.

### 4.6 Viết ngữ cảnh từ đồ thị

- **Ge và cộng sự** (ACL 2025) so sánh các thứ tự liệt kê đồ thị. Liệt kê theo thứ tự duyệt theo chiều rộng tăng độ chính xác của bài kiểm tra liên thông khoảng 11 điểm so với thứ tự ngẫu nhiên, trên đồ thị nhân tạo 5–15 nút \[40\].
- **Xypolopoulos và cộng sự** (chưa công bố chính thức) báo cáo rằng sắp xếp cạnh theo bậc của nút, kèm đánh lại nhãn nút, cho mức tăng lớn nhất, trên đồ thị nhân tạo \[43\].
- **Canedo** (chưa công bố chính thức) báo cáo điều ngược lại trên hỏi–đáp Wikidata với các LLM mạnh: định dạng, thứ tự và kích thước đồ thị con không tạo khác biệt đo được ở câu nhiều bước \[44\].
- **Dissecting GraphRAG** (TACL 2026) phân tích Graph RAG theo từng bước: chất lượng dựng đồ thị quan trọng nhất; ngữ cảnh viết theo template tốt hơn bản tóm tắt do LLM viết \[41\].
- **GTSQA** (chưa công bố chính thức) cung cấp 32.099 câu hỏi từ Wikidata, mỗi câu kèm tập sự kiện cần để trả lời. Tác giả nêu rõ bộ dữ liệu không có câu hỏi tổng hợp, lọc hay phủ định \[42\].

Các kết quả về thứ tự và định dạng trái ngược nhau giữa các nghiên cứu \[40, 43, 44\]. Chưa tìm thấy kết quả cho đồ thị không gian có hướng với LLM mã nguồn mở cỡ nhỏ.

### 4.7 Dựng đồ thị từ văn bản bằng LLM

| Công trình | Nơi công bố | Cách làm |
| --- | --- | --- |
| LightRAG (Guo và cs.) \[12\] | Findings of EMNLP 2025 | LLM trích thực thể và quan hệ, rồi gộp các thực thể và quan hệ trùng nhau. Bài không mô tả bước kiểm tra lại đồ thị và không bàn về chiều của quan hệ |
| HippoRAG 2 (Gutiérrez và cs.) \[13\] | ICML 2025 | LLM trích bộ ba tự do, không theo khuôn định sẵn; thêm liên kết giữa các thực thể đồng nghĩa. Việc lọc bộ ba bằng LLM chỉ diễn ra khi có câu hỏi |
| EDC (Zhang, Soh) \[45\] | EMNLP 2024 | Ba bước: trích tự do, định nghĩa các kiểu quan hệ, chuẩn hóa |
| KGGen (Mo và cs.) \[46\] | NeurIPS 2025 | Trích rồi gom nhóm nhiều lần để gộp thực thể và quan hệ trùng |
| AutoGraph-R1 (Tsang và cs.) \[47\] | ACL 2026 | Huấn luyện mô hình dựng đồ thị bằng học tăng cường; phần thưởng là mức hữu ích của đồ thị khi dùng trong RAG |
| GraphJudge (Huang và cs.) \[48\] | Chưa công bố chính thức (arXiv 2025) | Một LLM đã tinh chỉnh đánh giá và loại bỏ các bộ ba sai |
| Ilves và cs. \[49\] | KG-LLM Workshop @ LREC 2026 | So bộ ba do LLM trích với bộ ba do người gán nhãn: F1 của bộ ba chỉ 4,2–39,9%, trong khi F1 của thực thể là 74,1–84,0% |

Hạn chế do tác giả nêu: GraphJudge cho rằng đồ thị dùng để đối chiếu có thể không đáng tin cậy \[48\]. Ilves và cộng sự rà soát thủ công một mẫu và thấy 61,5% bộ ba do LLM trích không có trong dữ liệu đối chiếu, dù nhiều bộ ba trong số đó đúng theo văn bản; vì vậy F1 tính tự động thấp hơn chất lượng thật \[49\].

Chưa tìm thấy công trình đo và sửa riêng lỗi **chiều của quan hệ**. GraphJudge tạo ví dụ sai bằng cách thay thực thể ở cuối bộ ba, không đảo chiều \[48\].

### 4.8 Tổng hợp: cách biểu diễn nào đã được thử với dạng câu hỏi nào

Bảng dưới ghi lại kết luận của chính các bài được trích, kèm bộ dữ liệu. Ký hiệu: ✓ = bài báo cáo kết quả tốt; ✗ = bài báo cáo kết quả kém; ◐ = các bài cho kết quả khác nhau; ? = chưa tìm thấy kết quả.

| Cách biểu diễn | Tra cứu (gần với L1) | Quan hệ, nhiều bước (gần với L2–L3) | Tính toán trên đồ thị (gần với L4–L5) |
| --- | --- | --- | --- |
| Văn bản + RAG | ✓ \[1, 2\] – y khoa, tiểu thuyết, hỏi–đáp mở | ✗ \[1, 2\] – như trên | ✗ \[9\] – OpenStreetMap |
| Văn bản kèm quan hệ trực tiếp | ✓ \[4\] – y sinh (không tách theo dạng câu hỏi) | ✓ \[4\] – như trên | ? |
| Đồ thị do LLM dựng | ◐ \[1\] – y khoa, tiểu thuyết | ◐ \[1, 4\] – hơn RAG trong \[1\], kém RAG trong \[4\] | ? |
| Đồ thị con của đồ thị có sẵn | ◐ \[4, 5\] – y sinh; đồ thị nhân tạo | ◐ \[4, 5\] – như trên | ◐ \[6\] – đồ thị nhân tạo |
| Công cụ hoặc truy vấn | ✓ \[9\] – OpenStreetMap, câu một bước | ✗ \[9\] – OpenStreetMap, câu nhiều bước | ? |

Mỗi ô đến từ một bộ dữ liệu khác nhau, nên không so sánh trực tiếp các ô với nhau được. Ba ô ở cột tính toán chưa có kết quả trong phạm vi đã khảo sát.

### 4.9 Khoảng trống nghiên cứu

| # | Vấn đề còn mở | Căn cứ | Luận văn làm gì | Câu hỏi |
| --- | --- | --- | --- | --- |
| 1 | Mỗi nghiên cứu chỉ so sánh vài cách biểu diễn, trên một bộ dữ liệu riêng | \[1, 4, 5, 9\] | So sánh năm cách trên một đồ thị và một bộ câu hỏi chia theo dạng | RQ1 |
| 2 | Nguyên nhân lỗi mới được phân tích ở mức tổng thể, chưa theo dạng câu hỏi và cách biểu diễn | \[1, 4\] | Dùng thông tin cần thiết của từng câu hỏi để xác định lỗi ở khâu nào, cho từng dạng câu hỏi và từng cách biểu diễn | RQ2 |
| 3 | Chưa tìm thấy việc đo thông tin bị mất hoặc sai lệch, nhất là chiều của quan hệ, khi LLM dựng đồ thị từ văn bản | \[48, 49\] | Kiểm tra từng sự kiện cần thiết trong đồ thị do LLM dựng | RQ3 |
| 4 | Câu hỏi về lộ trình và khoảng cách là điểm yếu đã biết của LLM; tài nguyên tiếng Việt về giao thông tập trung vào luật và biển báo | \[8, 14\] | Bộ câu hỏi tiếng Việt trên mạng đường, có câu tìm đường và câu tổng hợp, đáp án tính bằng thuật toán | RQ1 |
| 5 | Chưa tìm thấy việc chọn cách truy xuất theo câu hỏi mà có công cụ tính toán trên đồ thị, hoặc được đánh giá trên câu tìm đường và tổng hợp | \[4, 26, 28–31, 38\] | Phương pháp chọn giữa M1–M4 cho từng câu hỏi | RQ4 |

## 5. Cơ sở lý thuyết

### 5.1 Sinh văn bản tăng cường truy xuất (RAG)

RAG kết hợp một mô hình sinh với một bộ truy xuất: với mỗi câu hỏi, hệ thống tìm các đoạn văn liên quan trong kho tài liệu và đưa chúng vào đầu vào của mô hình sinh \[51\]. Ở dạng phổ biến, tài liệu được chia đoạn, mã hóa thành vector, và các đoạn gần câu hỏi nhất được thêm vào prompt.

### 5.2 Graph RAG

Graph RAG tổ chức tri thức thành đồ thị gồm thực thể và quan hệ, để việc truy xuất đi theo liên kết giữa các thông tin. Có hai nhánh:

- **Dựng đồ thị từ văn bản.** Edge và cộng sự dùng LLM trích đồ thị thực thể từ văn bản, chia đồ thị thành các cụm và tóm tắt từng cụm, để trả lời câu hỏi mang tính toàn cục trên cả kho văn bản \[52\]. LightRAG trích thực thể và quan hệ, rồi truy xuất ở hai mức: chi tiết và khái quát \[12\]. HippoRAG 2 trích bộ ba và dùng thuật toán Personalized PageRank trên đồ thị để truy xuất \[13\].
- **Dùng đồ thị có sẵn.** Hệ thống không dựng đồ thị mà chọn ra một đồ thị con liên quan đến câu hỏi từ một đồ thị đã có \[7, 39\].

### 5.3 Mạng lưới đường như một đồ thị có hướng

Mạng đường được mô hình hóa thành đồ thị có hướng G = (V, E). Mỗi nút là một giao lộ hoặc điểm cụt, có tọa độ. Mỗi cạnh là một đoạn đường có hướng, với thuộc tính như tên đường, chiều dài, chiều lưu thông và cấp đường. OSMnx tải dữ liệu OpenStreetMap và dựng đồ thị dạng này \[15\]. Đường một chiều được biểu diễn bằng một cạnh theo chiều được phép; đường hai chiều bằng hai cạnh ngược nhau.

### 5.4 Đường đi ngắn nhất

Khi trọng số cạnh không âm (ở đây là chiều dài đoạn đường), thuật toán Dijkstra tìm được đường đi ngắn nhất từ một nút nguồn \[53\]. Trên đồ thị có hướng, kết quả tự động tuân theo chiều của đường một chiều. Luận văn dùng thuật toán này để tính đáp án cho câu hỏi lộ trình (L4), và làm một công cụ của M4.

### 5.5 Viết đồ thị thành văn bản cho LLM

LLM nhận đầu vào là một chuỗi ký tự, nên đồ thị phải được viết thành chữ. Các cách thường gặp: danh sách cạnh; danh sách bộ ba (thực thể, quan hệ, thực thể); nhóm theo loại quan hệ; hoặc câu văn tự nhiên. Lựa chọn cách viết ảnh hưởng đáng kể đến độ chính xác \[5\], và vị trí của thông tin trong một đầu vào dài ảnh hưởng đến việc LLM có dùng nó hay không \[16\].

### 5.6 Gọi công cụ và truy vấn

Thay vì đọc đồ thị, LLM có thể viết ra một lời gọi hàm hoặc một câu truy vấn (bằng ngôn ngữ Cypher hoặc SQL). Chương trình thực thi lời gọi đó trên đồ thị và trả kết quả về cho LLM \[9, 11\]. Khi đó phần tính toán do chương trình đảm nhiệm; LLM chỉ cần hiểu câu hỏi, chọn đúng thao tác và truyền đúng tham số.

### 5.7 Công cụ thống kê

- **Khoảng tin cậy cho một tỉ lệ:** với n câu hỏi, nửa độ rộng của khoảng tin cậy 95% cho độ chính xác không vượt quá 1,96·√(0,25/n).
- **Kiểm định McNemar:** so sánh hai tỉ lệ đo trên cùng một tập câu hỏi \[24\], theo hướng dẫn về kiểm định ý nghĩa thống kê trong xử lý ngôn ngữ tự nhiên \[23\].
- **Hệ số κ của Cohen:** đo mức đồng thuận giữa hai người đánh giá, có trừ đi phần đồng thuận do ngẫu nhiên \[22\].

## 6. Phương pháp nghiên cứu

Các mục ghi "dự kiến" là lựa chọn thiết kế hoặc ước lượng, sẽ được chốt trong quá trình thực hiện.

### 6.1 Dữ liệu: đồ thị mạng lưới đường

- **Nguồn:** OpenStreetMap, tải và chuyển thành đồ thị có hướng bằng OSMnx \[15\].
- **Thành phần:** nút là giao lộ hoặc điểm cụt, có tọa độ. Cạnh là đoạn đường có hướng, với các thuộc tính: tên đường, chiều dài, chiều lưu thông, cấp đường; số làn và tốc độ tối đa nếu có.
- **Phạm vi (dự kiến):** mạng đường chính của nhiều khu vực thuộc TP.HCM. Đơn vị ranh giới của "khu vực" (phường hoặc đơn vị khác) và số khu vực được chốt ở giai đoạn 1, theo kích thước đồ thị.
- **Tiền xử lý (dự kiến):** gộp các đoạn liên tiếp cùng tên đường; chuẩn hóa tên đường tiếng Việt (dấu, viết tắt, ví dụ "Đường 3/2" và "Ba Tháng Hai"); gán mỗi đoạn đường vào khu vực chứa nó; chỉ dùng các thuộc tính có đủ dữ liệu.
- **Đối chiếu với thực tế (dự kiến):** mọi đáp án đúng theo OpenStreetMap. Một mẫu khoảng 100–200 đoạn đường được đối chiếu thủ công với một nguồn độc lập về chiều lưu thông và giao cắt; tỉ lệ khớp được báo cáo cùng kết quả.

**Kích thước đồ thị.** Luận văn chỉ gọi đồ thị là "lớn" theo một nghĩa cụ thể: khi viết toàn bộ đồ thị thành chữ thì không đặt vừa trong giới hạn đầu vào của LLM được dùng. Điều này sẽ được kiểm tra bằng số token ở giai đoạn 1. Bảng dưới đặt đồ thị của luận văn cạnh đồ thị trong một số nghiên cứu liên quan.

| Nghiên cứu | Đồ thị | Kích thước |
| --- | --- | --- |
| Chen và cs. \[4\] | STaRK-Prime (đồ thị tri thức y sinh) | Khoảng 129 nghìn thực thể, 8,1 triệu quan hệ |
| CypherBench \[11\] | 11 đồ thị lấy từ Wikidata | Tổng 7,8 triệu thực thể |
| MapQA \[9\] | Cơ sở dữ liệu OpenStreetMap của Nam California và Illinois | Khoảng 699 nghìn thực thể địa lý |
| Ge và cs. \[40\] | Đồ thị nhân tạo | 5–15 nút |
| Luận văn | Mạng đường chính của nhiều khu vực TP.HCM | Số nút, số cạnh và số token sẽ đo ở giai đoạn 1 |

### 6.2 Năm cách biểu diễn

Cả năm cách dùng **cùng một nguồn tri thức** là đồ thị chuẩn. Văn bản của M1 được sinh tự động từ đồ thị chuẩn. M2 dựng lại một đồ thị từ văn bản đó. M3 và M4 dùng trực tiếp đồ thị chuẩn.

| Mã | Cách biểu diễn | LLM nhận được gì | Ví dụ | Cơ sở |
| --- | --- | --- | --- | --- |
| **M0** | Không truy xuất | Chỉ câu hỏi | – | Làm mốc: LLM tự biết được bao nhiêu |
| **M1** | Văn bản + RAG | Một số đoạn mô tả đường gần câu hỏi nhất. Mỗi đoạn mô tả một con đường: các đường giao với nó và thuộc tính của nó | "Đường Lê Lợi: giao với Nguyễn Huệ, Pasteur…; hai chiều; dài khoảng … m" | Cấu hình S1, S2 trong \[4\] |
| **M2** | Đồ thị do LLM tự dựng | Kết quả truy xuất trên đồ thị mà một hệ Graph RAG dựng từ văn bản của M1 | (Lê Lợi) –giao→ (Pasteur), do LLM trích | LightRAG \[12\], HippoRAG 2 \[13\] |
| **M3** | Đồ thị con của đồ thị chuẩn | Phần đồ thị chuẩn nằm trong k bước quanh các đường được nhắc trong câu hỏi, viết thành chữ | Lê Lợi –(giao)– Pasteur; Pasteur –(một chiều)→ … | Cấu hình S3, S5 trong \[4\]; G-Retriever \[7\] |
| **M4** | Công cụ trên đồ thị chuẩn | Kết quả của hàm hoặc truy vấn mà LLM gọi; chương trình thực hiện phần tính toán | `shortest_path(A, B)`, `neighbors("Lê Lợi")`, truy vấn Cypher | LLM viết SQL trong \[9\]; LLM viết Cypher trong \[11\] |

Bốn điểm cần làm rõ:

**M2 hoạt động thế nào.** Hệ Graph RAG chia văn bản thành đoạn và yêu cầu LLM liệt kê thực thể và quan hệ dưới dạng bộ ba, ví dụ (Pasteur, là, đường một chiều) hoặc (Pasteur, giao, Lê Lợi). Sau đó hệ gộp các thực thể trùng nhau thành một đồ thị và truy xuất trên đồ thị đó khi có câu hỏi \[4, 12\]. Tình huống này tương ứng với trường hợp thực tế chỉ có tài liệu mà không có đồ thị sẵn, ví dụ kho tài liệu vận hành đường cao tốc trong \[25\]. M2 không được nhìn thấy đồ thị chuẩn; nhờ vậy sau đó có thể đối chiếu đồ thị M2 dựng ra với đồ thị chuẩn (RQ3).

**M3 với câu hỏi tổng hợp (L5).** Câu L5 không nhắc tên đường mà nêu tên một khu vực. Với các câu này, M3 lấy đồ thị con của khu vực được nêu. Nếu đồ thị con vượt giới hạn đầu vào thì bị cắt bớt theo giới hạn, và tỉ lệ bị cắt được ghi lại.

**M4 đo điều gì.** Với câu lộ trình (L4), M4 có sẵn hàm tìm đường ngắn nhất, cũng là thuật toán dùng để tính đáp án. Nếu LLM gọi đúng hàm với đúng tham số thì câu trả lời đúng. Vì vậy M4 không đo khả năng tìm đường. M4 đo ba việc LLM phải làm: nhận ra đúng tên đường và giao lộ trong câu hỏi, chọn đúng công cụ, và truyền đúng tham số; cùng với chi phí. Để thấy mức hỗ trợ của công cụ ảnh hưởng thế nào, M4 dự kiến chạy ở hai mức: có các hàm chuyên dụng, và chỉ có truy vấn Cypher tổng quát.

**Những gì được giữ cố định.** LLM trả lời, lời hướng dẫn trong prompt, định dạng câu trả lời và giới hạn độ dài ngữ cảnh được giữ nguyên giữa các cách. Chỉ cách biểu diễn và truy xuất thay đổi, theo nguyên tắc "cùng điều kiện, đổi một thành phần" của \[3, 4\].

### 6.3 Bộ câu hỏi

#### Năm dạng câu hỏi

| Dạng | Tên | Ví dụ | Đáp án được tính bằng | Dạng đáp án |
| --- | --- | --- | --- | --- |
| L1 | Thuộc tính | "Đường Pasteur có phải đường một chiều không?" | Đọc thuộc tính chiều lưu thông | Có / Không |
| L2 | Kề cận | "Những đường nào giao với đường Lê Lợi?" | Lấy các đường có chung giao lộ với Lê Lợi | Tập tên đường |
| L3 | Nhiều bước, có hướng | "Đi dọc Nguyễn Huệ về phía sông, giao lộ thứ hai là với đường nào?" | Duyệt các giao lộ theo thứ tự dọc đường | Tên đường |
| L4 | Lộ trình | "Lộ trình hợp lệ ngắn nhất từ giao lộ A đến giao lộ B là gì, dài bao nhiêu?" | Thuật toán Dijkstra trên đồ thị có hướng \[53\] | Dãy tên đường và số mét |
| L5 | Tổng hợp trên một khu vực nêu tên | "Phường X có bao nhiêu đường một chiều?"; "Đường nào dài nhất trong phường X?" | Đếm hoặc tìm giá trị lớn nhất trên các đoạn đường thuộc khu vực | Số hoặc tên đường |

Các dạng được xếp theo độ khó tăng dần, theo cách GraphRAG-Bench chia mức từ tra cứu đến suy luận và tổng hợp \[1\]. L4 và L5 là nhóm câu hỏi cần tính toán, điểm yếu được ghi nhận trong \[8, 9\]. Mọi câu L5 đều nêu rõ tên khu vực, để câu hỏi không mơ hồ.

#### Quy trình tạo câu hỏi

Quy trình gồm năm bước: viết template → chọn ngẫu nhiên đường hoặc giao lộ trên đồ thị → chương trình tính đáp án → LLM viết lại câu hỏi → người rà soát.

- **Template** do học viên viết cho từng dạng. Chương trình điền vào chỗ trống tên đường hoặc giao lộ có thật, rồi tính đáp án từ đồ thị. Cách làm này theo MapQA, vốn sinh câu hỏi và đáp án từ OpenStreetMap bằng template \[9\], và theo CypherBench, vốn sinh câu hỏi tự động rồi để LLM viết lại \[11\].
- **Đáp án** luôn được tính từ đồ thị. Không có đáp án nào do người hoặc LLM viết.
- **LLM viết lại** để câu hỏi tự nhiên và đa dạng hơn. Việc viết lại có thể làm đổi nghĩa, ví dụ đảo chiều một quan hệ; CypherBench xử lý việc này bằng ba vòng kiểm tra bằng LLM, rồi nhóm tác giả rà lại toàn bộ tập kiểm tra \[11\]. Trong luận văn, người rà soát kiểm tra việc giữ nguyên nghĩa.

#### Quy mô (dự kiến)

- **Khoảng 2.000 câu sinh từ template, 400 câu mỗi dạng.** Với 400 câu, nửa độ rộng của khoảng tin cậy 95% cho độ chính xác trong một dạng không quá 1,96·√(0,25/400) ≈ 4,9 điểm phần trăm.
- **Khoảng 100 câu do người viết tự do**, bởi một người không tham gia viết template, để bộ câu hỏi không chỉ gồm nội dung do máy sinh \[17\]. Đáp án của các câu này cũng được tính bằng chương trình trên đồ thị.

#### Kiểm soát chất lượng (dự kiến)

- **Rà soát toàn bộ.** Học viên rà soát toàn bộ khoảng 2.000 câu theo ba tiêu chí: câu hỏi tự nhiên trong tiếng Việt; không mơ hồ và có một đáp án đúng; bản viết lại giữ nguyên nghĩa của template.
- **Người thứ hai.** Một người không tham gia tạo dữ liệu rà soát độc lập một mẫu ngẫu nhiên 10–20%, lấy đều theo năm dạng. Luận văn báo cáo hệ số κ của Cohen \[22\] giữa hai người, và tỉ lệ câu phải sửa hoặc loại. Câu mà hai người đánh giá khác nhau được thảo luận để sửa hoặc loại.
- **Vì sao hai người.** Đây là mức đã dùng ở các bộ dữ liệu gần đề tài. MapEval để ít nhất hai thành viên kiểm tra và xử lý bất đồng, với mức đồng thuận ban đầu 76% \[8\]. MapVerse để hai người kiểm tra độc lập từng cặp hỏi–đáp \[17\]. CypherBench để nhóm tác giả rà toàn bộ tập kiểm tra \[11\]. Các bài này không báo cáo hệ số κ.
- **Kiểm thử chương trình tính đáp án** trên các đồ thị nhỏ đã được kiểm tra bằng tay.

#### Thông tin lưu kèm mỗi câu hỏi

Mỗi câu hỏi được lưu cùng với: thông tin cần thiết (tập sự kiện cần để trả lời); một cờ cho biết câu hỏi có phụ thuộc chiều lưu thông hay không; dạng câu hỏi và số bước; mức khó khi nhận ra tên đường (tên trùng, viết tắt). Các trường này phục vụ RQ2, RQ3 và phương pháp đề xuất ở RQ4.

### 6.4 Phương pháp đề xuất cho RQ4

#### Hướng chính: chọn cách biểu diễn theo từng câu hỏi

Ý tưởng: với mỗi câu hỏi, chọn cách biểu diễn rẻ nhất mà đủ tốt; khi câu trả lời không đáng tin thì chuyển sang cách mạnh hơn. Cơ sở là hai kết quả: không kiểu truy xuất nào tốt nhất ở mọi câu hỏi \[31\], và chọn kiểu truy xuất theo câu hỏi giảm được chi phí mà giữ độ chính xác \[29, 30\]. Thành phần thực hiện việc chọn được gọi là *bộ định tuyến*.

| Thành phần | Thiết kế dự kiến | Cơ sở |
| --- | --- | --- |
| Tập lựa chọn | M1, M2, M3, M4 | Các công trình hiện có chọn giữa RAG và Graph RAG \[29, 31, 35\]. Chưa tìm thấy công trình có công cụ tính toán trên đồ thị trong tập lựa chọn; gần nhất là \[4\], với agent chọn giữa công cụ truy xuất tài liệu và công cụ truy xuất đồ thị con |
| Đầu vào của bộ định tuyến | Câu hỏi, và một số đặc điểm của câu hỏi như số tên đường được nhắc, có từ chỉ lộ trình hoặc tổng hợp hay không | Phân loại độ phức tạp của câu hỏi \[26\]; phân loại dựa trên câu hỏi \[29, 31\] |
| Nhãn để huấn luyện | Với mỗi câu hỏi huấn luyện: cách rẻ nhất trả lời đúng (lấy từ kết quả chạy M1–M4), kết hợp với việc ngữ cảnh có chứa đủ thông tin cần thiết hay không | Lấy nhãn từ kết quả chạy như \[26\]. Việc dùng thêm thông tin cần thiết là điểm chưa tìm thấy trong các công trình đã khảo sát |
| Chuyển sang cách mạnh hơn | Nếu câu trả lời không qua được một bước kiểm tra (ví dụ lộ trình đi ngược chiều, hoặc LLM tỏ ra không chắc chắn) thì thử cách mạnh hơn | Tăng dần mức truy xuất kèm kiểm tra trong A2RAG \[37\]; bước kiểm tra trong HybGRAG \[36\] |
| Mục tiêu | Độ chính xác và chi phí trung bình mỗi câu hỏi | Tính cả chi phí khi huấn luyện trong \[30\]; tách chi phí chuẩn bị và chi phí mỗi câu hỏi trong \[31\] |

Dạng cụ thể của bộ định tuyến (một bộ phân loại nhỏ hay một LLM nhỏ) sẽ được chốt sau khi có kết quả RQ1.

**Phương pháp đề xuất được so sánh với bốn mốc:**

1. Cách biểu diễn đơn lẻ tốt nhất, tính trên toàn bộ câu hỏi.
2. Chọn theo dạng câu hỏi cho trước: mỗi dạng L1–L5 dùng cách tốt nhất của dạng đó theo kết quả RQ1.
3. Bộ phân loại độ phức tạp câu hỏi theo kiểu Adaptive-RAG \[26\].
4. Lựa chọn lý tưởng: luôn chọn cách rẻ nhất trả lời đúng. Đây là cận trên, không đạt được trong thực tế.

Bộ định tuyến được huấn luyện và đánh giá trên hai phần tách rời của bộ câu hỏi. Các template dùng cho phần đánh giá không xuất hiện trong phần huấn luyện.

#### Hướng dự phòng: dựng đồ thị có kiểm tra

Nếu kết quả RQ1 cho thấy một cách biểu diễn tốt nhất ở mọi dạng câu hỏi, thì việc chọn theo câu hỏi không còn chỗ cải thiện. Khi đó luận văn chuyển sang cải thiện M2 bằng hai việc: yêu cầu LLM trích đồ thị theo một khuôn định sẵn (loại nút, loại quan hệ, quan hệ có chiều), và thêm một bước kiểm tra chiều của quan hệ sau khi trích.

- *Cơ sở:* trích theo khuôn và chuẩn hóa trong EDC \[45\]; dùng LLM để loại bộ ba sai trong GraphJudge \[48\]; chưa tìm thấy công trình sửa riêng lỗi chiều của quan hệ (mục 4.7).
- *Đánh giá:* tỉ lệ sự kiện được giữ đúng, bị mất, bị sai lệch, và độ chính xác trả lời của M2, trước và sau khi cải thiện.

**Thời điểm quyết định:** sau khi có kết quả sơ bộ trên khoảng 200 câu hỏi (tuần 14, mục 10), học viên và giảng viên hướng dẫn chọn hướng chính hoặc hướng dự phòng.

## 7. Thiết kế thực nghiệm và độ đo đánh giá

### 7.1 Thí nghiệm chính (RQ1)

| Yếu tố | Các giá trị |
| --- | --- |
| Cách biểu diễn | M0, M1, M2, M3, M4 |
| Dạng câu hỏi | L1–L5, khoảng 400 câu mỗi dạng |
| LLM (dự kiến) | 2–3 mô hình mã nguồn mở chạy trên máy của học viên, gồm ít nhất một mô hình nhỏ (khoảng 7–8 tỉ tham số) và một mô hình lớn hơn |
| Quy mô (dự kiến) | Khoảng 2.000 câu × 5 cách × 3 LLM ≈ 30.000 lượt chạy |

Kết quả là một bảng độ chính xác theo *cách biểu diễn × dạng câu hỏi* cho từng LLM, kèm số đo chi phí. Hai cách biểu diễn được so sánh trên cùng tập câu hỏi bằng kiểm định McNemar \[24\], theo hướng dẫn trong \[23\].

### 7.2 Thí nghiệm bóc tách

Mỗi thí nghiệm dưới đây thay đổi một thành phần để đo ảnh hưởng của riêng thành phần đó.

| Mã | Thí nghiệm | Mục đích | Câu hỏi | Cơ sở |
| --- | --- | --- | --- | --- |
| A1 | **Cho sẵn thông tin cần thiết:** đưa đúng các sự kiện cần thiết của câu hỏi vào prompt | Biết mức tốt nhất LLM đạt được khi không còn lỗi truy xuất. Khoảng cách giữa mức này và kết quả của từng cách biểu diễn là phần lỗi do truy xuất | RQ2 | Tách việc truy xuất khỏi việc sử dụng như \[4\]; cho sẵn đồ thị con đúng như trong \[41, 44\] |
| A2 | **Kiểm tra đồ thị của M2:** với từng sự kiện cần thiết, xác định nó được giữ đúng, bị mất, hay bị sai lệch trong đồ thị của M2 | Đếm số sự kiện ở mỗi trạng thái, tách riêng lỗi sai chiều. Tính độ chính xác trên các câu hỏi phụ thuộc vào sự kiện bị mất hoặc sai lệch | RQ3 | \[4\] chỉ so đồ thị tự trích với đồ thị có sẵn qua độ chính xác cuối; so bộ ba với dữ liệu đối chiếu trong \[21, 49\] |
| A3 | **Cách viết đồ thị thành chữ:** danh sách bộ ba, nhóm theo loại quan hệ, hoặc câu văn; M1 có và không có danh sách đường giao | Ảnh hưởng của cách viết và thứ tự | RQ1 | Cách viết làm độ chính xác đổi 4,8–61,8% \[5\]; thêm quan hệ trực tiếp nâng Hit@1 từ 0,61 lên 0,70 \[4\]; kết quả về thứ tự trái ngược nhau \[40, 44\] |
| A4 | **Kích thước đồ thị:** tăng dần số khu vực | Cách nào giảm chất lượng nhanh nhất khi đồ thị lớn lên | RQ1 | Phân tích khả năng mở rộng trong \[1\] |
| A5 (tùy chọn) | **Thành phố thứ hai:** chạy lại thí nghiệm chính ở dạng rút gọn (khoảng 100 câu mỗi dạng, một LLM) trên mạng đường chính của một thành phố khác | Thứ hạng của các cách biểu diễn có giữ nguyên trên một đồ thị đường khác hay không. Chỉ thực hiện nếu còn thời gian sau tuần 24 | RQ1 | – |

**Cách xác định trạng thái của một sự kiện trong A2 (dự kiến).** Đồ thị của M2 có thể có cấu trúc khác đồ thị chuẩn, nên không so trực tiếp hai đồ thị. Thay vào đó, từng sự kiện cần thiết được kiểm tra theo ba bước:

1. Tìm trong đồ thị của M2 các nút ứng với những tên đường xuất hiện trong sự kiện, sau khi chuẩn hóa tên.
2. Lấy các quan hệ và mô tả gắn với những nút đó, rồi phân loại sự kiện thành *giữ đúng*, *mất* hoặc *sai lệch*. Việc phân loại dùng luật so khớp trước; trường hợp luật không quyết định được thì dùng một LLM.
3. Học viên kiểm tra bằng tay một mẫu khoảng 200 sự kiện và báo cáo tỉ lệ khớp giữa kết quả tự động và kết quả kiểm tra tay.

Cùng cách so khớp này được dùng ở RQ2 để xác định một sự kiện cần thiết có mặt trong ngữ cảnh hay không.

### 7.3 Thí nghiệm cho phương pháp đề xuất (RQ4)

- So sánh phương pháp đề xuất với bốn mốc ở mục 6.4, trên phần đánh giá của bộ câu hỏi.
- Báo cáo độ chính xác theo từng dạng câu hỏi, chi phí trung bình mỗi câu hỏi, và tỉ lệ câu hỏi được chuyển đến từng cách biểu diễn.
- Bóc tách hai thành phần: bỏ bước chuyển sang cách mạnh hơn; và dùng nhãn huấn luyện chỉ lấy từ kết quả chạy, không dùng thông tin cần thiết.
- Kiểm tra thêm trên khoảng 100 câu do người viết tự do, để biết phương pháp có giữ được kết quả với câu hỏi không sinh từ template hay không.

### 7.4 Độ đo

Các độ đo dưới đây đều đã được dùng trong các công trình trước (cột "Đã dùng trong"; \[9\] và \[10\] chưa công bố chính thức). Vì đáp án và thông tin cần thiết đều lấy từ đồ thị chuẩn, các độ đo được tính trực tiếp, không cần LLM chấm điểm.

| Cần kiểm tra điều gì | Độ đo | Áp dụng cho | Đã dùng trong | Điều chỉnh trong luận văn |
| --- | --- | --- | --- | --- |
| Câu trả lời đúng hay sai | Tỉ lệ câu trả lời khớp đáp án | L1, L3, L5 | NLGraph \[6\], Talk like a Graph \[5\], MapEval \[8\], MapQA \[9\] | – |
| Câu có nhiều đáp án đúng | F1 trên tập đáp án | L2 | RoG \[20\] | Cho điểm từng phần, thay vì chỉ đúng hết hoặc sai hết |
| Đáp án là khoảng cách | Đúng nếu lệch trong một ngưỡng (mét) | L4 (độ dài lộ trình) | MapQA: đúng nếu lệch dưới 100 m \[9\] | Báo cáo thêm sai số tương đối |
| Lộ trình | Ba tiêu chí: hợp lệ, đúng luật, tối ưu | L4 (lộ trình) | Bài đường đi ngắn nhất trong NLGraph \[6\]; ba tiêu chí trong MapReason-OSM \[10\] | "Đúng luật" ở đây là không đi ngược đường một chiều |
| Thông tin cần thiết có trong ngữ cảnh không | Tỉ lệ sự kiện cần thiết có mặt trong ngữ cảnh | RQ2 | Evidence recall trong GraphRAG-Bench \[1\]; các độ đo tương tự trong RAGChecker \[18\] và RAGAs \[19\] | Tính trực tiếp từ đồ thị chuẩn |
| LLM có dùng được thông tin không | Tỉ lệ trả lời đúng khi thông tin cần thiết đã có trong ngữ cảnh | RQ2 | Context utilization trong RAGChecker \[18\]; tỉ lệ truy xuất và tỉ lệ chọn trong \[4\] | Tính trực tiếp từ đồ thị chuẩn |
| Đồ thị của M2 có giữ đúng thông tin không | Tỉ lệ sự kiện cần thiết được giữ đúng, bị mất, bị sai lệch | RQ3 | So bộ ba với dữ liệu đối chiếu trong Text2KGBench \[21\] và Ilves và cs. \[49\] | Đo theo sự kiện thay vì theo cấu trúc; tách riêng lỗi sai chiều |
| Chi phí | Số token của prompt, thời gian trả lời, thời gian và số token để chuẩn bị dữ liệu | RQ1, RQ4 | GraphRAG-Bench \[1\], Zhou và cs. \[3\], Chen và cs. \[4\], RAGRouter-Bench \[31\] | – |

**Xác định lỗi ở khâu nào (RQ2).** Mỗi câu trả lời sai được kiểm tra lần lượt qua ba khâu, và được gán cho khâu đầu tiên bị hỏng:

1. Hệ thống có nhận ra đúng tên đường và giao lộ trong câu hỏi không? Nếu không: *lỗi nhận diện tên*.
2. Thông tin cần thiết có trong ngữ cảnh không? Nếu không: *lỗi truy xuất*.
3. Thông tin đã có mà LLM vẫn trả lời sai: *lỗi sử dụng*.

Riêng với M2 có thêm một khả năng: thông tin bị mất hoặc sai lệch ngay từ khi dựng đồ thị. Trường hợp này được xác định qua thí nghiệm A2.

**Không dùng LLM để chấm câu trả lời.** Mọi câu hỏi đều có đáp án tính bằng thuật toán, nên câu trả lời được chấm bằng chương trình. Han và cộng sự đã phân tích thiên lệch khi dùng LLM để chấm điểm \[2\].

### 7.5 Môi trường thực nghiệm (dự kiến)

- **Đồ thị:** thư viện OSMnx \[15\] và NetworkX; cơ sở dữ liệu đồ thị Neo4j để chạy truy vấn Cypher của M4.
- **M2:** LightRAG \[12\] và HippoRAG 2 \[13\], với cấu hình mặc định của tác giả.
- **LLM:** mô hình mã nguồn mở chạy trên máy của học viên; M1 và M2 dùng chung một mô hình mã hóa vector.
- **Khả năng lặp lại:** cố định giá trị khởi tạo ngẫu nhiên, phiên bản dữ liệu OpenStreetMap và prompt; công bố mã nguồn và bộ câu hỏi.

## 8. Kết quả dự kiến và đóng góp

### 8.1 Sản phẩm dự kiến

1. Đồ thị chuẩn của khu vực nghiên cứu đã làm sạch, kèm báo cáo về mức đầy đủ của thuộc tính và tỉ lệ khớp với thực tế.
2. Bộ câu hỏi tiếng Việt khoảng 2.100 câu thuộc năm dạng, mỗi câu kèm đáp án và thông tin cần thiết; chương trình sinh câu hỏi dùng lại được cho thành phố khác.
3. Cài đặt năm cách biểu diễn M0–M4 trong cùng một khung thực nghiệm.
4. Bảng độ chính xác và chi phí theo cách biểu diễn và dạng câu hỏi; kết quả xác định lỗi theo khâu; số đo thông tin bị mất và sai lệch trong đồ thị do LLM dựng.
5. Phương pháp đề xuất cho RQ4 và kết quả so với các mốc.
6. Quyển luận văn; bản thảo bài báo nếu kết quả cho phép.

### 8.2 Đóng góp

| # | Đóng góp | Trả lời |
| --- | --- | --- |
| 1 | So sánh có kiểm soát năm cách biểu diễn đồ thị cho LLM, trên một đồ thị thực và một bộ câu hỏi chia theo dạng. Kết quả là hướng dẫn chọn cách biểu diễn theo dạng câu hỏi, kèm độ chính xác và chi phí | RQ1 |
| 2 | Xác định lỗi ở khâu nào (nhận diện tên, truy xuất, sử dụng) cho từng dạng câu hỏi và từng cách biểu diễn | RQ2 |
| 3 | Đo mức thông tin bị mất và sai lệch khi LLM tự dựng đồ thị, theo từng sự kiện cần thiết, có tách riêng lỗi sai chiều, và liên hệ với lỗi trả lời | RQ3 |
| 4 | Một phương pháp chọn cách biểu diễn theo câu hỏi, có công cụ tính toán trên đồ thị trong tập lựa chọn | RQ4 |
| 5 | Bộ câu hỏi tiếng Việt trên mạng lưới đường, có đáp án kiểm chứng được, và quy trình tạo câu hỏi | RQ1–RQ4 |

Các đóng góp 1, 2, 3 và 5 không phụ thuộc vào việc giả thuyết nào được xác nhận. Nếu các cách dùng trực tiếp đồ thị chuẩn hơn rõ ở câu hỏi khó, luận văn cho biết hơn ở dạng nào và hơn bao nhiêu. Nếu văn bản kèm quan hệ cho kết quả tương đương, như trong \[4\], luận văn kiểm tra được kết quả đó trên một lĩnh vực mới.

## 9. Rủi ro và phương án xử lý

| Rủi ro | Phương án xử lý |
| --- | --- |
| Thuộc tính trong OpenStreetMap của TP.HCM thiếu hoặc không nhất quán | Khảo sát mức đầy đủ của thuộc tính ở giai đoạn 1; chỉ dùng thuộc tính có đủ dữ liệu; đối chiếu một mẫu với thực tế (mục 6.1) |
| Câu hỏi sinh từ template thiếu tự nhiên | LLM viết lại, người rà soát toàn bộ, và thêm khoảng 100 câu do người viết \[17\] |
| LLM viết lại làm đổi nghĩa câu hỏi | Người rà soát kiểm tra việc giữ nghĩa, theo vấn đề được nêu trong \[11\] |
| Khó khớp tên đường tiếng Việt (dấu, viết tắt, tên trùng giữa các khu vực) | Bước chuẩn hóa tên; báo cáo riêng lỗi nhận diện tên |
| Văn bản của M1 quá đều đặn, làm M2 dễ hơn thực tế | Nêu rõ là giới hạn (mục 2.5); nếu còn thời gian, viết lại một phần văn bản bằng LLM cho đa dạng hơn và chạy lại M2 |
| Dựng đồ thị cho M2 bằng LLM chạy trên máy tốn nhiều thời gian | Giới hạn kích thước đồ thị cho M2 nếu cần; báo cáo thời gian và số token như một kết quả \[1\] |
| Một cách biểu diễn tốt nhất ở mọi dạng câu hỏi, nên việc chọn theo câu hỏi không còn chỗ cải thiện | Chuyển RQ4 sang hướng dự phòng (mục 6.4); tập trung vào phân tích lỗi và quan hệ giữa chi phí và độ chính xác |
| Hướng chọn cách truy xuất theo câu hỏi đã có nhiều công trình gần, trong đó có một bài tại EMNLP 2026 \[30\] | Giới hạn phát biểu đóng góp vào ba điểm chưa tìm thấy trong khảo sát: có công cụ tính toán trên đồ thị trong tập lựa chọn; đánh giá trên câu tìm đường và tổng hợp; nhãn huấn luyện có dùng thông tin cần thiết. Cập nhật khảo sát trước khi viết luận văn |
| Bộ định tuyến học thuộc dấu hiệu của template | Tách template giữa phần huấn luyện và phần đánh giá; kiểm tra thêm trên câu do người viết |
| Tài nguyên tính toán không đủ cho khoảng 30.000 lượt chạy | Giảm số LLM còn 2; chạy các thí nghiệm bóc tách trên một phần câu hỏi, lấy đều theo dạng |

## 10. Kế hoạch thực hiện

Tổng thời gian dự kiến là 28 tuần. Một số giai đoạn chồng lên nhau có chủ đích.

| Tuần | Giai đoạn | Sản phẩm |
| --- | --- | --- |
| 0–4 | Giai đoạn 1: dựng đồ thị và khảo sát OpenStreetMap | Đồ thị chuẩn đã làm sạch; báo cáo mức đầy đủ của thuộc tính; chốt phạm vi và kích thước đồ thị; kết quả đối chiếu với thực tế |
| 3–10 | Giai đoạn 2: xây dựng và rà soát bộ câu hỏi | Template; khoảng 2.000 câu hỏi kèm thông tin cần thiết; kết quả rà soát và hệ số κ |
| 7–14 | Giai đoạn 3: cài đặt M0–M4 | Năm cách biểu diễn chạy được; kết quả sơ bộ trên khoảng 200 câu hỏi |
| 14 | **Thời điểm quyết định** | Xác nhận thiết kế; chọn hướng chính hoặc hướng dự phòng cho RQ4 |
| 14–20 | Giai đoạn 4: thí nghiệm chính và bóc tách A1–A4 | Bảng kết quả đầy đủ cho RQ1–RQ3; phân tích lỗi |
| 18–24 | Giai đoạn 5: phương pháp đề xuất (RQ4) | Cài đặt, huấn luyện, so sánh với các mốc |
| 22–28 | Giai đoạn 6: phân tích và viết | Quyển luận văn; bản thảo bài báo (tùy kết quả); thí nghiệm A5 nếu còn thời gian |

**Các buổi báo cáo với giảng viên hướng dẫn:** tuần 4 (phạm vi dữ liệu), tuần 10 (bộ câu hỏi), tuần 14 (kết quả sơ bộ và hướng cho RQ4), tuần 20 (kết quả RQ1–RQ3), tuần 24 (kết quả RQ4).

## 11. Bố cục dự kiến của luận văn

| Chương | Nội dung |
| --- | --- |
| 1. Giới thiệu | Bối cảnh, lý do chọn đề tài, mục tiêu, câu hỏi nghiên cứu, phạm vi, đóng góp |
| 2. Cơ sở lý thuyết và công trình liên quan | RAG, Graph RAG, LLM suy luận trên đồ thị, hỏi–đáp trên bản đồ, chọn cách truy xuất theo câu hỏi, dựng đồ thị bằng LLM; khoảng trống nghiên cứu |
| 3. Dữ liệu và bộ câu hỏi | Đồ thị mạng lưới đường; năm dạng câu hỏi; quy trình tạo và rà soát |
| 4. Các cách biểu diễn đồ thị cho LLM | Thiết kế và cài đặt M0–M4; những gì được giữ cố định |
| 5. Thực nghiệm so sánh và phân tích lỗi | Kết quả RQ1–RQ3; các thí nghiệm bóc tách |
| 6. Phương pháp đề xuất | Thiết kế, thực nghiệm và kết quả RQ4 |
| 7. Kết luận và hướng phát triển | Tóm tắt kết quả, giới hạn, hướng mở rộng |
| Tài liệu tham khảo, phụ lục | Danh sách template, prompt, ví dụ câu hỏi, kết quả chi tiết |

Một hướng mở rộng nếu còn thời gian: kết hợp đồ thị đường với các ràng buộc từ luật giao thông, ví dụ quy định hạn chế phương tiện \[14\].

## Tài liệu tham khảo

**Tình trạng công bố.** Các tài liệu sau mới có trên arXiv, chưa công bố chính thức tại hội nghị hoặc tạp chí có phản biện (tính đến ngày 01/12/2026): \[2\], \[9\], \[10\], \[21\], \[25\], \[29\], \[31\], \[35\], \[37\], \[42\], \[43\], \[44\], \[48\], \[50\], \[52\]. Hai tài liệu công bố tại workshop có phản biện: \[4\], \[49\]. Các tài liệu còn lại đã công bố tại hội nghị hoặc tạp chí có phản biện.

&#91;1\] Z. Xiang et al. *When to Use Graphs in RAG: A Comprehensive Analysis for Graph Retrieval-Augmented Generation* (GraphRAG-Bench). ICLR 2026. arXiv:2506.05690.

&#91;2\] H. Han et al. *RAG vs. GraphRAG: A Systematic Evaluation and Key Insights.* arXiv:2502.11371, 2025.

&#91;3\] Y. Zhou et al. *In-depth Analysis of Graph-based RAG in a Unified Framework.* PVLDB 18(13), 2025. arXiv:2503.04338.

&#91;4\] L. Chen et al. *Is GraphRAG Needed? From Basic RAG to Graph-/Agentic Solutions with Context Optimization.* GEM Workshop @ ACL 2026. arXiv:2606.25656. https://aclanthology.org/2026.gem-main.40/

&#91;5\] B. Fatemi, J. Halcrow, B. Perozzi. *Talk like a Graph: Encoding Graphs for Large Language Models.* ICLR 2024. arXiv:2310.04560.

&#91;6\] H. Wang et al. *Can Language Models Solve Graph Problems in Natural Language?* (NLGraph). NeurIPS 2023. arXiv:2305.10037.

&#91;7\] X. He et al. *G-Retriever: Retrieval-Augmented Generation for Textual Graph Understanding and Question Answering.* NeurIPS 2024. arXiv:2402.07630.

&#91;8\] M. L. Dihan et al. *MapEval: A Map-Based Evaluation of Geo-Spatial Reasoning in Foundation Models.* ICML 2025. arXiv:2501.00316.

&#91;9\] Z. Li et al. *MapQA: Open-domain Geospatial Question Answering on Map Data.* arXiv:2503.07871, 2025.

&#91;10\] S. Venkatanarayanan, C. P. Isaac. *MapReason-OSM: Can Vision-Language Models Make Graph-Verifiable Mobility Decisions from Street Maps?* arXiv:2606.22597, 2026.

&#91;11\] Y. Feng, S. Papicchio, S. Rahman. *CypherBench: Towards Precise Retrieval over Full-scale Modern Knowledge Graphs in the LLM Era.* ACL 2025. arXiv:2412.18702.

&#91;12\] Z. Guo et al. *LightRAG: Simple and Fast Retrieval-Augmented Generation.* Findings of EMNLP 2025. arXiv:2410.05779.

&#91;13\] B. J. Gutiérrez et al. *From RAG to Memory: Non-Parametric Continual Learning for Large Language Models* (HippoRAG 2). ICML 2025. arXiv:2502.14802.

&#91;14\] S. T. Luu et al. *VLSP 2025 MLQA-TSR Challenge: Vietnamese Multimodal Legal Question Answering on Traffic Sign Regulation.* VLSP 2025.

&#91;15\] G. Boeing. *OSMnx: New Methods for Acquiring, Constructing, Analyzing, and Visualizing Complex Street Networks.* Computers, Environment and Urban Systems 65, 2017.

&#91;16\] N. F. Liu et al. *Lost in the Middle: How Language Models Use Long Contexts.* TACL 2024. arXiv:2307.03172.

&#91;17\] S. Bhat et al. *MapVerse: A Benchmark for Geospatial Question Answering on Diverse Real-World Maps.* WACV 2026. arXiv:2602.10518.

&#91;18\] D. Ru et al. *RAGChecker: A Fine-grained Framework for Diagnosing Retrieval-Augmented Generation.* NeurIPS 2024 (Datasets and Benchmarks).

&#91;19\] S. Es et al. *RAGAs: Automated Evaluation of Retrieval Augmented Generation.* EACL 2024 (System Demonstrations).

&#91;20\] L. Luo et al. *Reasoning on Graphs: Faithful and Interpretable Large Language Model Reasoning.* ICLR 2024. arXiv:2310.01061.

&#91;21\] N. Mihindukulasooriya et al. *Text2KGBench: A Benchmark for Ontology-Driven Knowledge Graph Generation from Text.* arXiv:2308.02357, 2023.

&#91;22\] J. Cohen. *A Coefficient of Agreement for Nominal Scales.* Educational and Psychological Measurement 20(1), 1960.

&#91;23\] R. Dror et al. *The Hitchhiker's Guide to Testing Statistical Significance in Natural Language Processing.* ACL 2018.

&#91;24\] Q. McNemar. *Note on the Sampling Error of the Difference Between Correlated Proportions or Percentages.* Psychometrika 12(2), 1947.

&#91;25\] Wang, Wang, Yu, Cui et al. *ExpressMind: A Multimodal Pretrained Large Language Model for Expressway Operation.* arXiv:2603.16495, 2026.

&#91;26\] S. Jeong et al. *Adaptive-RAG: Learning to Adapt Retrieval-Augmented Large Language Models through Question Complexity.* NAACL 2024. arXiv:2403.14403.

&#91;27\] A. Asai et al. *Self-RAG: Learning to Retrieve, Generate, and Critique through Self-Reflection.* ICLR 2024. arXiv:2310.11511.

&#91;28\] Z. Li et al. *StructRAG: Boosting Knowledge Intensive Reasoning of LLMs via Inference-time Hybrid Information Structurization.* ICLR 2025. arXiv:2410.08815.

&#91;29\] Guo, Su, Guan, Bai et al. *R²Adapter: A Routing and Rewriting Adapter for Efficient Hybrid RAG.* arXiv:2609.02894, 2026.

&#91;30\] D. Fan, C. Ji, Z. Wang, T. Chen, Q. Tan. *GraphRAG-Router: Learning Cost-Efficient Routing over GraphRAGs and LLMs with Reinforcement Learning.* EMNLP 2026. arXiv:2604.16401. https://aclanthology.org/2026.emnlp-main.2218/

&#91;31\] Z. Wang et al. *RAGRouter-Bench: A Dataset and Benchmark for Adaptive RAG Routing.* arXiv:2602.00296, 2026.

&#91;32\] Z. Jiang et al. *Active Retrieval Augmented Generation* (FLARE). EMNLP 2023. arXiv:2305.06983.

&#91;33\] W. Su et al. *DRAGIN: Dynamic Retrieval Augmented Generation based on the Real-time Information Needs of Large Language Models.* ACL 2024. arXiv:2403.10081.

&#91;34\] H. Wang et al. *SkewRoute: Training-Free LLM Routing for Knowledge Graph Retrieval-Augmented Generation via Score Skewness of Retrieved Context.* Findings of EMNLP 2025. arXiv:2505.23841.

&#91;35\] Y. Guo et al. *RouteRAG: Efficient Retrieval-Augmented Generation from Text and Graph via Reinforcement Learning.* arXiv:2512.09487, 2025.

&#91;36\] M.-C. Lee et al. *HybGRAG: Hybrid Retrieval-Augmented Generation on Textual and Relational Knowledge Bases.* ACL 2025. arXiv:2412.16311.

&#91;37\] J. Liu et al. *A2RAG: Adaptive Agentic Graph Retrieval for Cost-Aware and Reliable Reasoning.* arXiv:2601.21162, 2026.

&#91;38\] C. Mavromatis, S. Adeshina et al. *BYOKG-RAG: Multi-Strategy Graph Retrieval for Knowledge Graph Question Answering.* EMNLP 2025. arXiv:2507.04127.

&#91;39\] M. Li, S. Miao, P. Li. *Simple is Effective: The Roles of Graphs and Large Language Models in Knowledge-Graph-Based Retrieval-Augmented Generation* (SubgraphRAG). ICLR 2025. arXiv:2410.20724.

&#91;40\] Y. Ge et al. *Can Graph Descriptive Order Affect Solving Graph Problems with LLMs?* ACL 2025. arXiv:2402.07140.

&#91;41\] N. Nishida et al. *Dissecting GraphRAG: A Modular Analysis of Knowledge Structuring for Factoid Question Answering.* TACL 2026. https://aclanthology.org/2026.tacl-1.29/

&#91;42\] A. Cattaneo, C. Luschi, D. Justus. *Ground-Truth Subgraphs for Better Training and Evaluation of Knowledge Graph Augmented LLMs* (GTSQA). arXiv:2511.04473, 2025.

&#91;43\] C. Xypolopoulos et al. *Graph Linearization Methods for Reasoning on Graphs with Large Language Models.* arXiv:2410.19494, 2024.

&#91;44\] A. Canedo. *The Answer Path and the Grounding Instruction in LLM Question Answering over Knowledge Graphs.* arXiv:2609.10237, 2026.

&#91;45\] B. Zhang, H. Soh. *Extract, Define, Canonicalize: An LLM-based Framework for Knowledge Graph Construction.* EMNLP 2024. arXiv:2404.03868.

&#91;46\] B. Mo et al. *KGGen: Extracting Knowledge Graphs from Plain Text with Language Models.* NeurIPS 2025. arXiv:2502.09956.

&#91;47\] H. T. Tsang et al. *AutoGraph-R1: End-to-End Reinforcement Learning for Knowledge Graph Construction.* ACL 2026. arXiv:2510.15339.

&#91;48\] H. Huang et al. *Can LLMs be Good Graph Judge for Knowledge Graph Construction?* (GraphJudge). arXiv:2411.17388, 2024.

&#91;49\] M. Ilves, E. Barbu, J. Übi. *Large Language Models for Knowledge Graph Extraction: A Schema-Constrained Evaluation Framework.* KG-LLM Workshop @ LREC 2026. https://aclanthology.org/2026.kallm-1.21/

&#91;50\] R. Moratz et al. *Bilateral Spatial Reasoning about Street Networks: Graph-based RAG with Qualitative Spatial Representations.* arXiv:2512.15388, 2025.

&#91;51\] P. Lewis et al. *Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks.* NeurIPS 2020. arXiv:2005.11401.

&#91;52\] D. Edge et al. *From Local to Global: A Graph RAG Approach to Query-Focused Summarization.* arXiv:2404.16130, 2024.

&#91;53\] E. W. Dijkstra. *A Note on Two Problems in Connexion with Graphs.* Numerische Mathematik 1, 269–271, 1959.

&#91;54\] Y. Yamada et al. *Evaluating Spatial Understanding of Large Language Models.* TMLR, 2024. arXiv:2310.14540.

&#91;55\] S.-A. Kefalidis et al. *Benchmarking Geospatial Question Answering Engines Using the Dataset GeoQuestions1089.* ISWC 2023.

&#91;56\] D. Yu et al. *Spatial-RAG: Spatial Retrieval Augmented Generation for Real-World Geospatial Reasoning Questions.* Findings of ACL 2026. arXiv:2502.18470.
