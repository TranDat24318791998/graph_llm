# Báo cáo tiến độ giai đoạn 1: So sánh các cách biểu diễn đồ thị cho hệ hỏi–đáp dựa trên mô hình ngôn ngữ lớn, trên mạng lưới đường TP.HCM

**Học viên:** Trần Phan Quốc Đạt (MSHV 2470077) · **Ngành:** Khoa học Máy tính

**Tình trạng bản này:** bản nháp đang viết. Mục 1 đến mục 7 đã viết. Tác giả chưa duyệt.

## 1. Quan hệ với đề cương luận văn

### 1.1 Đề cương đặt ra điều gì

Đề cương luận văn (bản 3) đặt bài toán so sánh có kiểm soát các cách đưa một đồ thị cho mô hình ngôn ngữ lớn (LLM) để trả lời câu hỏi. Tri thức được giữ cố định: đó là mạng lưới đường TP.HCM lấy từ OpenStreetMap. Chỉ cách biểu diễn tri thức đó thay đổi. Câu hỏi viết bằng tiếng Việt và chia thành năm dạng:

| Dạng | Nội dung | Ví dụ |
| --- | --- | --- |
| L1 | Thuộc tính của một đường | Đường X là đường một chiều hay hai chiều? |
| L2 | Quan hệ kề nhau | Những đường nào giao với đường X? |
| L3 | Suy luận nhiều bước có xét chiều lưu thông | Từ giao lộ X–Y đi theo chiều của Y thì gặp đường nào tiếp theo? |
| L4 | Lộ trình hợp lệ ngắn nhất | Ô tô đi từ giao lộ A đến giao lộ B qua những đường nào? |
| L5 | Tổng hợp trên một khu vực | Phường P có bao nhiêu đường một chiều? |

Đề cương nêu bốn câu hỏi nghiên cứu. RQ1 hỏi cách biểu diễn nào cho kết quả tốt với dạng câu hỏi nào. RQ2 hỏi lỗi sinh ra ở khâu nào: tìm thông tin hay dùng thông tin. RQ3 hỏi đồ thị do LLM dựng từ văn bản giữ được bao nhiêu so với đồ thị gốc, đặc biệt là chiều lưu thông. RQ4 yêu cầu đề xuất một phương pháp tốt hơn hoặc rẻ hơn cách biểu diễn đơn lẻ tốt nhất.

### 1.2 Giai đoạn 1 làm phần nào

Giai đoạn 1 là một vòng làm hoàn chỉnh đầu tiên ở quy mô nhỏ: dựng đồ thị chuẩn, tạo bộ câu hỏi, cài đặt các cách biểu diễn, chạy và so sánh. Mục đích là có đủ mọi khâu chạy được từ đầu đến cuối và có số liệu sơ bộ cho RQ1–RQ3, trước khi mở rộng quy mô ở giai đoạn sau.

Bảng dưới đối chiếu từng phần của đề cương với việc đã làm trong giai đoạn 1.

| Nội dung trong đề cương | Giai đoạn 1 | Mục trong báo cáo |
| --- | --- | --- |
| Đồ thị mạng lưới đường (mục 6.1) | Một vùng hình chữ nhật khoảng 3,6 × 4,7 km quanh Quận 1 cũ; đủ mọi cấp đường ô tô đi được | 2 |
| Bộ câu hỏi, khoảng 400 câu mỗi dạng (mục 6.3) | 500 câu, 100 câu mỗi dạng | 3 |
| Năm cách biểu diễn M0–M4 (mục 6.2) | M0, M1, M2, M3 và hai biến thể của M3; chưa làm M4 | 4 |
| Mỗi cách biểu diễn là một họ cấu hình, được tinh chỉnh ngang nhau (mục 6.5) | Mỗi cách một cấu hình; kết quả ở mức thăm dò | 4, 7 |
| Thí nghiệm bóc tách A1–A5 (mục 7.2) | A1 (đưa sẵn thông tin cần thiết vào ngữ cảnh) và một bản đầu của A2 (đối chiếu đồ thị do LLM dựng với đồ thị chuẩn) | 4, 7.5 |
| Độ đo (mục 7.4) | Dùng đúng các độ đo của đề cương | 5 |
| Tập phát triển và tập kiểm tra (mục 6.3) | Toàn bộ 500 câu được coi là tập phát triển | 3 |
| Phương pháp đề xuất cho RQ4 (mục 6.4) | Chưa làm | Không có |

Vì mỗi cách biểu diễn mới chạy một cấu hình, các con số trong báo cáo này là kết quả thăm dò theo nghĩa của mục 6.5 đề cương. Chúng cho biết hệ thống chạy đúng và gợi ý hướng điều tra, nhưng chưa đủ để kết luận cách nào hơn cách nào.

## 2. Phương pháp dựng đồ thị chuẩn

### 2.1 Vai trò và nguyên tắc

Đồ thị chuẩn là nguồn duy nhất của mọi đáp án, mọi bằng chứng và mọi cách biểu diễn trong luận văn. Nếu đồ thị sai thì đáp án sai, và mọi phép so sánh phía sau mất ý nghĩa. Vì vậy đồ thị được dựng theo năm nguyên tắc sau.

1. **OpenStreetMap là chuẩn đối chiếu.** Hình học, chiều lưu thông, tên đường, số làn và cấp đường lấy nguyên từ OpenStreetMap và không được sửa. "Đáp án đúng" trong luận văn nghĩa là đúng theo OpenStreetMap tại thời điểm tải. Khi dữ liệu OpenStreetMap có vẻ lệch thực tế, trường hợp đó được ghi lại và các câu hỏi tránh con đường đó; dữ liệu không được chỉnh.
2. **Cách hiểu phải khớp với cách người dân hiểu.** OpenStreetMap ghi các đoạn và các điểm; người hỏi thì nói về con đường và giao lộ. Các quy tắc chuyển từ mức này sang mức kia được viết ra, cài đặt một lần, và kiểm thử trên các trường hợp nhỏ dựng tay (vòng xoay, đường đôi cắt một đường khác, làn rẽ, cầu vượt).
3. **Quy tắc trước, ngoại lệ sau.** Quy tắc tự động xử lý trường hợp chung. Một ngoại lệ chỉ được dùng khi quy tắc không quyết định được, phải có lý do viết ra, và được đếm.
4. **Không gộp chỉ vì gần nhau.** Các nút chỉ được gộp dọc theo những cạnh nối ngắn. Nếu gộp theo khoảng cách, một cây cầu vượt qua một con đường sẽ bị coi là giao lộ.
5. **Tìm đường trên cạnh gốc.** Giao lộ và con đường là các lớp đặt lên trên lớp cạnh. Đường đi ngắn nhất và việc kiểm tra tính hợp lệ luôn dùng từng cạnh có hướng của OpenStreetMap.

### 2.2 Các bước dựng đồ thị

```mermaid
flowchart TD
    A[OpenStreetMap] -->|OSMnx, không giản lược| B[Bản chụp mạng đường<br/>9.042 nút, 14.700 cạnh]
    A -->|Overpass| C[Quy định cấm rẽ<br/>347 quan hệ]
    B --> D[Giản lược có giữ ranh giới<br/>2.285 nút, 4.799 cạnh]
    C --> D
    D --> E[Giữ thành phần liên thông mạnh lớn nhất<br/>2.169 nút, 4.651 cạnh]
    E --> F[Lớp con đường<br/>528 đường]
    E --> G[Lớp giao lộ<br/>1.247 giao lộ]
    F --> H[Phiếu rà soát<br/>291 đường, 644 giao lộ]
    G --> H
    C --> I[Dãy cạnh bị cấm<br/>64 vô điều kiện, 220 theo giờ]
    H --> J[Đồ thị chuẩn đóng băng<br/>hcmc_district1_v3_p2]
    I --> J
    A -->|Overpass, cùng thời điểm| W[Ranh giới phường<br/>18 phường]
    W --> K[Lớp phường<br/>gán cạnh và con đường vào phường]
    J --> K
```

Các mục 2.3 đến 2.9 trình bày lần lượt từng bước.

### 2.3 Nguồn dữ liệu và phạm vi

Mạng đường được tải bằng OSMnx 2.1.2 \[15\] với loại mạng "drive" (mọi đường ô tô đi được) trong một hình chữ nhật cố định: kinh độ 106,680 đến 106,713 và vĩ độ 10,755 đến 10,797. Vùng này rộng khoảng 3,6 km theo chiều đông–tây và 4,7 km theo chiều bắc–nam, gồm Quận 1 cũ và một phần các quận lân cận. Dữ liệu được tải ngày 24/11/2026, không giản lược, gồm 9.042 nút và 14.700 cạnh có hướng.

Bản tải về được gọi là một *bản chụp* và được đóng băng: tệp được lưu cùng mã kiểm SHA-256, chương trình từ chối ghi đè, và mỗi lần đọc đều kiểm tra lại mã kiểm. OpenStreetMap thay đổi hằng ngày, nên muốn có dữ liệu mới thì phải tạo một bản chụp với mã định danh mới.

Các quy định cấm rẽ không có trong đồ thị của OSMnx. Chúng được tải riêng qua Overpass cho cùng hình chữ nhật, cùng ngày (dữ liệu Overpass ghi thời điểm 17:53 giờ UTC, bản chụp tải lúc 17:42), và cũng được đóng băng kèm mã kiểm. Có 347 quan hệ cấm rẽ.

### 2.4 Giản lược đồ thị

Dữ liệu thô có rất nhiều nút chỉ để mô tả đường cong. Giản lược là nối các cạnh liên tiếp qua những nút như vậy thành một cạnh. Cách giản lược mặc định của OSMnx nối cả những đoạn khác tên: trên một bản chụp thử, có 45 tổ hợp tên bị nối vào chung một cạnh, ví dụ một cây cầu bị nối vào con đường dẫn lên nó. Cạnh đã nối không tách lại được, và khi đó chiều dài cũng như danh sách đường giao của 56 con đường bị sai.

Vì vậy luận văn tự giản lược từ dữ liệu chưa giản lược. Một nút được giữ lại khi các cạnh tại đó khác nhau về một trong các thuộc tính: tên, cấp đường, chiều lưu thông, loại nút giao, cầu, hầm, số làn, tốc độ tối đa, quyền đi lại; hoặc khi nút đó thuộc một quy định cấm rẽ. Kết quả còn 2.285 nút và 4.799 cạnh, không còn cạnh nào mang nhiều tên.

Sau đó đồ thị được thu về thành phần liên thông mạnh lớn nhất, tức phần mà từ nút nào cũng đi được đến mọi nút khác theo đúng chiều. Bước này bỏ 116 nút và 148 cạnh, phần lớn là các đoạn bị cắt ở mép hình chữ nhật. Đồ thị cuối cùng có **2.169 nút và 4.651 cạnh có hướng, tổng chiều dài cạnh 350,4 km**. Không cạnh nào được thêm hay sửa.

### 2.5 Lớp con đường

Một *con đường* là tập các cạnh cùng tên tạo thành một tuyến. Các quy tắc:

- **So tên.** Hai cách viết được coi là cùng tên khi giống nhau sau khi chuẩn hóa: đưa về một dạng Unicode, sửa ký tự nhìn giống nhau (chữ "Ð" của tiếng Iceland bị gõ thay cho "Đ"), gộp khoảng trắng, viết thường, và bỏ chữ "Đường" ở đầu. Dạng bỏ dấu chỉ dùng để tra cứu, không bao giờ dùng để gộp tên, vì bỏ dấu sẽ gộp nhầm những tên khác nhau.
- **Gộp các mảnh cùng tên.** Các mảnh cùng tên là một con đường nếu cách nhau không quá 200 m đi theo mạng đường. Tên nào còn nằm ở nhiều mảnh xa hơn thì phải có một quyết định viết tay kèm lý do, nếu không chương trình dừng. Có 20 quyết định như vậy: 10 trường hợp gộp (một con đường bị ngắt quãng trong dữ liệu) và 10 trường hợp tách (hai con đường khác nhau trùng tên, ví dụ hai đường Cô Bắc cách nhau khoảng 4,5 km).
- **Phân loại.** Mỗi con đường thuộc một trong ba loại: đường thường, hẻm, hoặc đường nội bộ khu dân cư.
- **Địa danh không phải con đường.** Tên bắt đầu bằng "Công trường", "Quảng trường", "Vòng xoay", "Ngã ba" đến "Ngã bảy" là tên của một giao lộ. Có 8 địa danh như vậy. Riêng Công trường Lam Sơn được xử lý như một con đường, vì trên thực tế đó là một đoạn đường dài khoảng 200 m trước Nhà hát Thành phố.

Kết quả có 528 con đường: 299 đường thường (kể cả 8 địa danh), 212 hẻm và 17 đường nội bộ. Ngoài ra có 660 cạnh không tên, chủ yếu là làn rẽ và đoạn nối trong giao lộ.

**Chiều lưu thông của một con đường.** OpenStreetMap vẽ một đường đôi có dải phân cách thành hai tuyến một chiều song song. Nếu chỉ nhìn từng cạnh thì đường Nguyễn Huệ hay Lê Lợi sẽ bị coi là "một chiều", trái với cách hiểu thông thường. Vì vậy mỗi cạnh của một con đường được xếp vào một trong ba nhóm:

- *hai chiều*: có cạnh ngược lại của cùng con đường giữa hai nút đó;
- *một bên của đường đôi*: cạnh một chiều, và trong vòng 40 m tính từ điểm giữa có một cạnh một chiều khác của cùng con đường chạy theo hướng ngược lại;
- *một chiều*: các trường hợp còn lại.

Từ đó mỗi con đường có một trong bốn trạng thái:

| Trạng thái | Nghĩa | Số đường thường |
| --- | --- | --- |
| Hai chiều | Mọi cạnh là hai chiều | 181 |
| Hai chiều, có đoạn là đường đôi | Mọi cạnh là hai chiều hoặc một bên của đường đôi | 38 |
| Một chiều | Mọi cạnh một chiều, cùng một hướng suốt tuyến | 24 |
| Hỗn hợp | Các trường hợp khác, ví dụ đường có đoạn một chiều và đoạn hai chiều | 48 |

(Bảng tính trên 291 đường thường, không kể 8 địa danh.) Câu hỏi về chiều lưu thông không hỏi các đường "hỗn hợp", vì câu trả lời một chiều hay hai chiều không rõ ràng với chúng.

**Chiều dài của một con đường** được tính theo tim đường: cạnh hai chiều và cạnh thuộc đường đôi tính một nửa (vì mỗi đoạn được vẽ bằng hai cạnh), cạnh một chiều tính đủ. Tổng chiều dài tim đường của các đường thường là 161,9 km.

### 2.6 Lớp giao lộ

Một giao lộ thật thường là nhiều nút trong dữ liệu: vòng xoay là một vòng nhiều nút, chỗ một đường cắt đường đôi là hai nút, làn rẽ phải tạo thêm nút ở các góc. Nếu coi hai đường "giao nhau" chỉ khi chung một nút thì sẽ bỏ sót, ví dụ Phạm Ngọc Thạch và Lê Duẩn cùng đổ vào một vòng xoay nhưng chạm vòng ở hai nút khác nhau.

Một *giao lộ* là một nhóm nút được nối với nhau bằng các *cạnh trong giao lộ*. Cạnh trong giao lộ gồm:

- cạnh của vòng xoay và cạnh mang tên địa danh;
- cạnh nối không tên dài không quá 80 m (làn rẽ, đoạn nối);
- đoạn ngắn của đường cắt ngang nằm giữa hai bên của một đường đôi, dài không quá 40 m;
- cạnh có tên dài không quá 12 m nằm giữa hai nút giao.

Mọi nút giao khác tự nó là một giao lộ. Hai quy tắc bổ sung được thêm sau khi rà soát bằng mắt: mọi nhóm nút của cùng một địa danh là một giao lộ; và một giao lộ nhỏ được nhập vào giao lộ bên cạnh khi mọi đường thường của nó (ít nhất hai đường) đều có ở giao lộ kia và hai bên được nối bằng một cạnh không quá 60 m. Quy tắc thứ hai xử lý những ngã tư bị làn rẽ chia thành nhiều phần.

**Hai con đường giao nhau khi chúng cùng đến một giao lộ.** Định nghĩa này được dùng thống nhất cho câu hỏi, cho văn bản mô tả và cho việc tính đáp án.

Kết quả có 1.247 giao lộ: 981 giao lộ một nút, 134 giao lộ có đoạn nối, 88 chỗ cắt đường đôi, 32 giao lộ gồm các nút sát nhau, và 12 vòng xoay hoặc địa danh.

### 2.7 Quy định cấm rẽ

Trong 347 quan hệ cấm rẽ, 341 quan hệ áp dụng cho ô tô. Câu hỏi lộ trình của luận văn hỏi về ô tô, nên không thể bỏ qua chúng: trên một bộ 50 câu hỏi lộ trình thử nghiệm, 4 đáp án (8%) tính không xét cấm rẽ đã vi phạm một quy định cấm rẽ vô điều kiện.

Mỗi quy định được chuyển thành một *dãy cạnh bị cấm* trên đồ thị: cạnh đi vào, các cạnh dọc theo đoạn trung gian nếu có (trường hợp quay đầu hoặc rẽ trái qua dải phân cách), và cạnh đi ra. Kết quả với các quy định áp dụng cho ô tô:

| Nhóm | Số quy định |
| --- | --- |
| Vô điều kiện, chuyển được thành dãy cạnh bị cấm | 64 |
| Chỉ áp dụng theo giờ, chuyển được | 220 |
| Lối rẽ vốn đã không thể đi trên đồ thị (ví dụ rẽ ngược chiều đường một chiều) | 21 |
| Nằm ngoài đồ thị (đường không thuộc mạng ô tô của vùng) | 36 |
| Không chuyển được | 0 |

Các quy định vô điều kiện được áp dụng khi tìm đường. Thuật toán Dijkstra \[53\] được chạy trên các trạng thái có ghi những cạnh vừa đi qua, và bỏ mọi bước chuyển hoàn thành một dãy cạnh bị cấm; trọng số vẫn không âm nên kết quả vẫn là đường ngắn nhất trong các đường hợp lệ. Các quy định theo giờ không được áp dụng, vì câu hỏi không nêu giờ; thay vào đó, câu hỏi lộ trình nào có đáp án đi qua một quy định theo giờ thì bị loại.

### 2.8 Ranh giới phường

Câu hỏi dạng L5 tổng hợp trên một khu vực có tên, nên đồ thị cần biết mỗi con đường thuộc phường nào. Thông tin này được thêm thành một lớp riêng đặt cạnh đồ thị; đồ thị đã đóng băng không bị dựng lại.

**Nguồn.** Ranh giới phường lấy từ OpenStreetMap, là các quan hệ ranh giới hành chính cấp 6, mang tên phường sau đợt sắp xếp đơn vị hành chính năm 2025. Có 18 phường chạm vào hình chữ nhật, và chúng phủ kín vùng, không chồng lấn và không có khe hở. Ranh giới được truy vấn theo trạng thái dữ liệu tại đúng thời điểm tải bản chụp mạng đường (17:42 giờ UTC ngày 24/11/2026), nên ranh giới và mạng đường mô tả cùng một trạng thái của OpenStreetMap. Kết quả truy vấn được đóng băng kèm mã kiểm như bản chụp.

**Khó khăn chính: ranh giới phường thường chạy dọc theo một con đường.** Ví dụ đường Trần Hưng Đạo là ranh giới giữa phường Bến Thành và phường Cầu Ông Lãnh. Nét vẽ ranh giới và nét vẽ tim đường là hai nét riêng, cách nhau một hai mét, nên nếu gán theo vị trí thì con đường rơi vào một trong hai phường một cách ngẫu nhiên. Với đường đôi có ranh giới nằm ở dải phân cách, hai chiều của cùng một con đường còn rơi vào hai phường khác nhau. Có 24 đường thường ở trong tình huống này.

**Quy tắc gán cạnh.** Hình học được tính bằng mét (hệ tọa độ UTM múi 48N).

1. Cạnh có ít nhất 80% chiều dài nằm trong phạm vi 3 m quanh đường ranh giới chung của hai phường là *cạnh ranh giới* và thuộc cả hai phường.
2. Các cạnh khác thuộc mọi phường chứa ít nhất 20 m của nó. Nếu không phường nào chứa đủ 20 m (cạnh ngắn), cạnh thuộc phường chứa điểm giữa của nó.
3. Hai bên của một đoạn đường đôi luôn nhận cùng tập phường: mỗi bên nhận thêm các phường của bên kia.
4. Chương trình kiểm tra rằng hai chiều của mọi đoạn hai chiều có cùng tập phường, và dừng nếu không đúng.

**Quy tắc gán con đường.** Một con đường *đi qua* phường P nếu phần của nó thuộc P dài ít nhất 20 m theo tim đường. Một con đường *nằm trọn trong* phường P nếu P là phường duy nhất nó đi qua. Một con đường *là ranh giới* giữa P và Q nếu nó có cạnh ranh giới của cặp phường đó. Như vậy đường Trần Hưng Đạo đi qua cả Bến Thành và Cầu Ông Lãnh, và không nằm trọn trong phường nào. Ngưỡng 20 m ở mức con đường được thêm sau khi thấy ba con đường bị tính sang phường bên cạnh chỉ vì đoạn cuối dài 7 đến 12 m vươn qua con đường ranh giới (ví dụ Lương Hữu Khánh).

**Kết quả.** Trong 4.651 cạnh, 4.326 cạnh thuộc một phường theo vị trí, 217 cạnh là cạnh ranh giới, 29 cạnh thuộc nhiều phường theo chiều dài, 79 cạnh ngắn được gán theo điểm giữa; 234 cạnh nhận thêm phường từ bên kia của đường đôi. Trong 291 đường thường, 74 đường đi qua nhiều hơn một phường.

**Phường được dùng trong câu hỏi.** Hình chữ nhật cắt ngang nhiều phường. Nếu hỏi "phường P có bao nhiêu đường một chiều" với một phường chỉ có một phần nằm trong bản đồ, đáp án sẽ chỉ đúng cho phần đó. Vì vậy câu hỏi chỉ nêu tên những phường có ít nhất 90% chiều dài đường nằm trong hình chữ nhật. Có sáu phường như vậy:

| Phường | Phần chiều dài đường nằm trong bản đồ | Đường thường đi qua | Đường thường nằm trọn trong |
| --- | --- | --- | --- |
| Bến Thành | 100% | 53 | 31 |
| Tân Định | 100% | 46 | 29 |
| Xuân Hòa | 100% | 34 | 13 |
| Sài Gòn | 100% | 52 | 28 |
| Cầu Ông Lãnh | 97% | 21 | 9 |
| Khánh Hội | 94% | 42 | 30 |

**Độ nhạy với ngưỡng.** Đổi ngưỡng 3 m thành 2 m làm 4 đường thường đổi tập phường; đổi thành 5 m làm 3 đường đổi. Đổi ngưỡng 20 m của cạnh thành 10 m không đổi gì; đổi thành 40 m làm 2 cây cầu đổi.

### 2.9 Rà soát và đóng băng

Mỗi đường thường và mỗi giao lộ có ít nhất hai đường thường gặp nhau được lập một *phiếu rà soát*. Phiếu ghi các dữ kiện đã tính (trạng thái chiều, chiều dài theo từng nhóm cạnh, các giao lộ, các đường giao) và các cờ cảnh báo do chương trình tự đặt. Ví dụ về cờ: đường đôi có hai bên dài lệch nhau nhiều, đường thường bị cụt ở giữa vùng, giao lộ rộng hơn 80 m, đường có nhiều mảnh.

Có 291 phiếu đường và 644 phiếu giao lộ. Việc rà soát do Claude (một mô hình ngôn ngữ lớn của Anthropic, đóng vai trò trợ lý thực hiện) làm, không phải do người: mỗi phiếu được đối chiếu với dữ liệu OpenStreetMap; riêng 118 phiếu có cờ về hình học và 17 phiếu giao lộ sinh ra từ quy tắc nhập giao lộ được xem thêm trên bản đồ nền và ảnh vệ tinh. Kết quả:

- 914 phiếu được chấp nhận, mỗi cờ có lý do ghi kèm;
- 21 con đường bị loại khỏi câu hỏi. Đây là những chỗ dữ liệu OpenStreetMap thiếu hoặc không rõ, ví dụ Bùi Thị Xuân kết thúc cách Cách Mạng Tháng Tám khoảng 20 m mà không nối vào, hay cầu Dừa thiếu đoạn cầu. Các đường này vẫn nằm trong đồ thị để tìm đường.

Những vấn đề tìm thấy khi rà soát được sửa bằng cách đổi quy tắc chứ không sửa từng trường hợp, trừ một ngoại lệ có ghi lý do (Công trường Lam Sơn, mục 2.5).

Sau khi rà soát, đồ thị được đóng băng với mã `hcmc_district1_v3_p2`, kèm mã kiểm của từng tệp. Có 253 con đường được phép xuất hiện trong câu hỏi: đường thường, không phải địa danh, tên không trùng với đường khác trong vùng, và không bị loại khi rà soát.

### 2.10 Giới hạn

- **Phạm vi nhỏ.** Đồ thị chỉ phủ một vùng khoảng 17 km². Đề cương dự kiến nhiều khu vực; việc mở rộng thuộc giai đoạn sau.
- **Đúng theo OpenStreetMap, chưa đối chiếu với thực tế.** Việc đối chiếu một mẫu đoạn đường với nguồn độc lập (mục 6.1 đề cương) chưa làm.
- **Chưa có người rà soát độc lập.** Toàn bộ phiếu do Claude rà soát. Bước kiểm tra của học viên trên các phiếu có cờ và một mẫu ngẫu nhiên các phiếu không có cờ chưa thực hiện.
- **Cấm rẽ theo giờ không được mô hình hóa**, chỉ dùng để loại câu hỏi.
- **Các ngưỡng khoảng cách** (200 m, 80 m, 60 m, 40 m, 12 m) được chọn và kiểm tra trên vùng này; chưa biết chúng có phù hợp với vùng khác hay không.
- **Phường bị cắt ở mép.** Với Cầu Ông Lãnh và Khánh Hội, 3% và 6% chiều dài đường nằm ngoài bản đồ, nên số liệu tổng hợp của hai phường này là số liệu trên đồ thị chuẩn, có thể lệch so với toàn phường.
- **Mép vùng.** Con đường chạy ra ngoài hình chữ nhật bị cắt, nên chiều dài và danh sách đường giao của nó chỉ tính phần nằm trong vùng.

## 3. Phương pháp tạo bộ câu hỏi

### 3.1 Yêu cầu và nguyên tắc

Bộ câu hỏi giai đoạn 1 (phiên bản v0.4) gồm 500 câu, mỗi dạng L1–L5 có 100 câu. Bộ câu hỏi phải thoả ba yêu cầu của đề cương:

- **Đáp án do code tính từ đồ thị chuẩn.** Không có đáp án nào do người hay LLM viết. "Đúng" nghĩa là đúng theo dữ liệu OpenStreetMap đã đóng băng, không phải theo thực địa.
- **Mỗi câu hỏi ghi lại bằng chứng cần thiết:** tập nút và cạnh của đồ thị chuẩn mà ai muốn trả lời đúng cũng phải dùng đến. Bằng chứng là cơ sở để đo độ phủ bằng chứng của ngữ cảnh và để tách lỗi tìm thông tin khỏi lỗi dùng thông tin (mục 5).
- **Câu hỏi đa dạng về cách hỏi nhưng định nghĩa không đổi.** Cùng một khái niệm (ví dụ "đi qua phường") phải có cùng một nghĩa ở mọi câu.

So với các bộ câu hỏi thử trước đó (v0.2, v0.3: mỗi dạng một mẫu câu, LLM viết lại câu chữ), v0.4 thay đổi hai điểm. Thứ nhất, mỗi dạng có khoảng mười **đặc tả câu hỏi** khác nhau thay vì một. Thứ hai, không dùng LLM khi sinh câu hỏi: toàn bộ câu chữ được viết sẵn thành mẫu và được soát trước, nên bộ câu hỏi tái lập được từng byte.

### 3.2 Một câu hỏi được tạo ra như thế nào

```mermaid
flowchart TD
    G[Đồ thị chuẩn và lớp phường<br/>đã đóng băng] --> C[Liệt kê mọi ứng viên hợp lệ<br/>của từng đặc tả]
    S[Đặc tả câu hỏi<br/>ô trống, điều kiện hợp lệ,<br/>code tính đáp án và bằng chứng] --> C
    C --> Q[Lấy mẫu có hạt giống cố định<br/>theo hạn mức từng tầng]
    W[Năm mẫu câu tiếng Việt<br/>cho mỗi đặc tả] --> R[Điền ô trống vào mẫu câu]
    Q --> R
    R --> K[Kiểm tra tự động]
    K --> V[Kiểm tra độc lập:<br/>tính lại đáp án, soát câu chữ]
    V --> F[Đóng băng bộ câu hỏi<br/>kèm mã kiểm tra SHA-256]
```

Một **đặc tả** gồm bốn phần: các ô trống (đường, phường, ngưỡng độ dài, lộ trình...), điều kiện để một bộ giá trị là hợp lệ, hàm tính đáp án, và hàm tính bằng chứng. Với mỗi đặc tả, chương trình liệt kê **toàn bộ** ứng viên hợp lệ trên đồ thị, rồi mới lấy mẫu. Cách làm này cho biết sức chứa thật của từng đặc tả và cho phép phân tầng theo đáp án.

**Lấy mẫu.** Mỗi đặc tả có hạn mức theo tầng để đáp án không lệch (ví dụ câu hỏi có/không lấy một nửa "có", một nửa "không"; câu hỏi liệt kê chia theo số phần tử của đáp án). Bộ sinh số ngẫu nhiên của mỗi đặc tả được suy ra từ hạt giống chung (20261206) và tên đặc tả. Trong cùng một dạng, mỗi con đường được giao cho một đặc tả "sở hữu" để hạn chế một đường xuất hiện ở nhiều câu; tầng hiếm ứng viên nhất được lấy trước. Hai lần dựng cho kết quả giống nhau từng byte.

**Câu chữ.** Mỗi đặc tả có năm mẫu câu tiếng Việt viết sẵn (tổng cộng 250 mẫu), khác nhau về cách diễn đạt và giọng hỏi nhưng dùng chung các cụm từ cố định cho những khái niệm có định nghĩa:

| Cụm từ cố định | Định nghĩa |
| --- | --- |
| "nằm trọn trong phường P" | Con đường không đi qua phường nào khác ngoài P |
| "đi qua phường P" | Có ít nhất 20 m tim đường trong P; đường chạy dọc ranh giới của P cũng tính |
| "đường một chiều trên toàn tuyến" | Mọi đoạn của con đường đều một chiều |
| "giao với" | Hai đường gặp nhau hoặc nối trực tiếp tại cùng một giao lộ (kể cả ngã ba) |
| "tuân thủ đường một chiều và các biển cấm rẽ" | Lộ trình hợp lệ cho ô tô trên đồ thị chuẩn |
| "không tính hẻm và đường nội bộ" | Chỉ xét các đường loại thông thường |

Các mẫu câu trong giai đoạn 1 do mô hình Claude viết theo đặc tả và được đọc soát lại trên câu hỏi đã điền; tác giả sẽ duyệt 100 câu (20 câu mỗi dạng) trước khi dùng bộ câu hỏi cho kết quả chính thức.

### 3.3 Đường và phường nào được hỏi

- **Đường được nêu tên trong câu hỏi:** đường loại thông thường, tên không trùng với đường khác, không phải cầu hay đường dẫn lên cầu. Có 236 đường như vậy, trong đó 19 đường một chiều trên toàn tuyến.
- **Giao lộ được nêu tên** bằng hai đường ("giao lộ giữa đường A và đường B") chỉ khi hai đường đó gặp nhau ở đúng một giao lộ.
- **Phường được hỏi:** sáu phường có ít nhất 90% mạng đường nằm trong khu vực bản đồ (Bến Thành, Tân Định, Xuân Hòa, Sài Gòn, Cầu Ông Lãnh, Khánh Hội). Các phường bị mép bản đồ cắt nhiều không được hỏi vì số đếm trên chúng sẽ thiếu.
- **Phạm vi được nói rõ một lần trong lời nhắc trả lời:** mọi độ dài, số đếm và giao lộ chỉ tính trong khu vực bản đồ; phường là phường theo địa giới có hiệu lực từ ngày 1/7/2025.

### 3.4 Các đặc tả của từng dạng

| Dạng | Số đặc tả | Nội dung các đặc tả (số câu) |
| --- | --- | --- |
| L1 | 10 | Có phải đường một chiều; loại chiều lưu thông (chọn a/b/c); có đoạn có dải phân cách; độ dài; dài hơn một ngưỡng; đường nào dài hơn; nằm trọn trong phường nào; có đi qua phường P; đi qua mấy phường; có đoạn làm ranh giới phường (mỗi đặc tả 10 câu) |
| L2 | 10 | Các đường giao với X (12); hai đường có giao nhau (10); đường nào trong bốn đường giao với X (10) và không giao với X (10); các đường khác cùng gặp tại giao lộ A–B (10); các đường gặp nhau tại một công trường, vòng xoay (8); đường giao với cả A và B (10); các đường một chiều giao với X (10); các đường đi qua phường P giao với X (10); X có giao với cả ba đường (10) |
| L3 | 10 | Trên đường một chiều: giao lộ tiếp theo, giao lộ thứ hai, giao lộ liền trước; có chạy được từ A đến B; gặp A hay B trước; các giao lộ ở giữa; độ dài giữa hai giao lộ; điểm đầu và điểm cuối theo chiều xe chạy. Trên đường hai chiều: giao lộ tiếp theo theo một hướng đi cho trước (mỗi đặc tả 10 câu) |
| L4 | 9 | Lộ trình ngắn nhất và độ dài (18); chỉ độ dài (10); đường đầu tiên chuyển sang (10); số con đường trên lộ trình (12); một lộ trình cho trước có hợp lệ (10); lộ trình nào ngắn hơn (10); lượt về có dài hơn lượt đi ít nhất 20% (10); có đến được trong một quãng đường cho trước (10); lộ trình có chạy trên đường S (10) |
| L5 | 11 | Số đường theo loại chiều lưu thông trong phường (10); số đường dài hơn ngưỡng (10); số đường đi qua phường P giao với X (16); so sánh hai phường (10); phường đứng đầu trong ba phường (10); các đường đi qua cả hai phường (8); đường dài nhất trong phường (8); tổng chiều dài đường trong phường (6); các đường chạy dọc ranh giới hai phường (6); số đường hai chiều giao với X (8); số đường giao với cả A và B (8) |

Đáp án thuộc bảy kiểu: có/không, số, tên đường, tập tên đường, tên phường, chữ cái của phương án, và lộ trình (dãy tên đường kèm độ dài). Cách chấm từng kiểu nêu ở mục 5.

### 3.5 Kiểm tra độ tin cậy

Độ tin cậy của bộ câu hỏi dựa trên bốn lớp kiểm tra.

1. **Kiểm thử đơn vị trên bản đồ nhỏ dựng tay.** Code tính đáp án của mọi đặc tả được kiểm thử trên các đồ thị nhỏ mà đáp án kiểm được bằng mắt (có hai phường, đường đôi, đường ranh giới, công trường, cầu, một lộ trình đổi vì cấm rẽ và một lộ trình đổi vì đường một chiều).
2. **Kiểm tra tự động ở mỗi lần dựng:** giá trị ô trống có mặt trong câu; bộ chấm chấp nhận đáp án chuẩn; bằng chứng khác rỗng và nằm trong đồ thị; mọi đường được nêu tên đều thuộc tập được phép hỏi; không trùng câu, không trùng bộ giá trị; không cặp điểm đầu–cuối nào của L4 dùng hai lần.
3. **Tính lại đáp án độc lập.** Hai chương trình kiểm tra được viết riêng, không đọc code sinh câu hỏi, tính lại đáp án của toàn bộ 500 câu của bản dựng thử: trên bản dựng thử đầu, 300/300 câu L1, L2, L5 khớp và 199/200 câu L3, L4 khớp; trên bản cuối (sau khi sửa), 500/500 câu khớp. Thuật toán Dijkstra [53] có xét cấm rẽ được viết lại độc lập và khớp với thư viện trên 110 lộ trình (sai khác dưới 10⁻⁶ m). Câu duy nhất không khớp không sai đáp án mà phụ thuộc một quy ước đo chưa viết ra (vị trí của một giao lộ gồm hai nút cách nhau 48 m); quy ước đã được ghi thành văn và những ứng viên nhạy với quy ước này bị loại.
4. **Soát câu chữ.** Toàn bộ 500 câu đã điền được đọc lại, không kèm đáp án, đối chiếu với định nghĩa của đặc tả. Lượt soát tìm ra bốn lỗi có hệ thống và năm lỗi đơn lẻ, tất cả được sửa ở mức mẫu câu hoặc điều kiện hợp lệ, không sửa tay câu nào: (i) "đi qua phường" với đường chạy dọc ranh giới chỉ được định nghĩa ở 2 trong khoảng 30 mẫu câu; (ii) từ "cắt" loại mất các đường kết thúc ở ngã ba trong khi đáp án tính theo "giao với"; (iii) thiếu "trong khu vực bản đồ" ở câu hỏi về đường bị mép bản đồ cắt; (iv) tên bắt đầu bằng chữ "Đường" (như "Đường Số 9") đứng sai vị trí trong câu liệt kê; cùng các chỗ dễ hiểu hai nghĩa như "đi qua một con đường" (chạy trên hay băng ngang).

Bộ câu hỏi được đóng băng ngày 06/12/2026 tại `data/benchmark/v0.4/` (500 câu; mã SHA-256 của tệp câu hỏi bắt đầu bằng `b78040d9`). Tệp kê khai đi kèm ghi hạt giống, phiên bản đồ thị và lớp phường cùng mã kiểm tra của chúng, và mã kiểm tra của tệp cấu hình và năm tệp mẫu câu, nên bất kỳ ai cũng dựng lại được đúng bộ câu hỏi này.

### 3.6 Giới hạn

- **Câu chữ do mô hình viết và mô hình soát.** Lượt duyệt của người (100 câu) chưa thực hiện ở thời điểm viết bản nháp này.
- **Ít đường một chiều.** Chỉ có 19 đường một chiều trên toàn tuyến được phép nêu tên, nên các câu L3 lặp lại trên cùng một số đường (mỗi đường làm đường chính từ 1 đến 8 lần).
- **Cấm rẽ đóng vai trò nhỏ.** Chỉ 3,3% cặp điểm đầu–cuối hợp lệ của L4 có lộ trình thay đổi khi bỏ qua cấm rẽ; trong 100 câu L4 có 6 câu như vậy, và không câu L3 nào hỏi trực tiếp về cấm rẽ (trên đồ thị này chỉ có 2 trường hợp "không được rẽ" hỏi được). Ngược lại, 80 câu L4 có đáp án thay đổi khi bỏ qua chiều lưu thông.
- **Loại bỏ lộ trình qua cấm rẽ theo giờ.** Khoảng 30% cặp điểm của L4 bị loại vì lộ trình ngắn nhất đi qua một quy định cấm rẽ có điều kiện thời gian, để đáp án không phụ thuộc giờ trong ngày.
- **Không có độ dài tối thiểu cho một con đường.** OpenStreetMap có những đường thông thường rất ngắn (vài mét đến 40 m); chúng được giữ nguyên vì đồ thị chuẩn là căn cứ duy nhất.
- **Toàn bộ 500 câu thuộc tập phát triển.** Giai đoạn 1 không có tập kiểm tra; việc chia tập thực hiện khi mở rộng bộ câu hỏi.

## 4. Các phương pháp được thử nghiệm

### 4.1 Khung chung

Mọi phương pháp dùng chung một mô hình trả lời, một lời nhắc, một định dạng đáp án và một ngân sách ngữ cảnh. Chỉ phần **ngữ cảnh** đưa vào lời nhắc thay đổi.

```mermaid
flowchart LR
    Q[Câu hỏi] --> R{Cách biểu diễn}
    G[(Đồ thị chuẩn<br/>và lớp phường)] --> T[Văn bản mô tả<br/>từng con đường]
    T --> M1[M1: tìm đoạn văn<br/>theo độ tương tự]
    T --> X[LLM trích thực thể,<br/>quan hệ] --> M2[M2: LightRAG]
    G --> M3[M3, M3N: đồ thị con<br/>quanh thực thể trong câu hỏi]
    T --> M3T[M3T: văn bản chọn<br/>theo đồ thị]
    G --> M3T
    G --> A1[A1T, A1G: bằng chứng<br/>của câu hỏi]
    R --> M0[M0: không ngữ cảnh]
    M0 & M1 & M2 & M3 & M3T & A1 --> P[Lời nhắc chung<br/>ngữ cảnh ≤ 16.000 ký tự]
    P --> L[LLM trả lời JSON] --> S[Chấm bằng chương trình]
```

| Yếu tố giữ cố định | Giá trị trong vòng này |
| --- | --- |
| Lời nhắc trả lời | `answer_v2`: vai trò, hai câu nêu phạm vi (khu vực bản đồ; phường theo địa giới từ 1/7/2025), ngữ cảnh, câu hỏi, định dạng JSON theo kiểu đáp án |
| Ngân sách ngữ cảnh | 16.000 ký tự cho mọi phương pháp; ngữ cảnh dài hơn bị cắt theo quy tắc sắp xếp riêng của phương pháp và được đếm |
| Tham số sinh | Nhiệt độ 0, hạt giống 0, tối đa 1.024 token đầu ra |
| Mô hình nhúng | bge-m3 (véc-tơ dày 1.024 chiều) |
| Nhận diện thực thể trong câu hỏi | So khớp tên đường thông thường và tên phường (đứng sau chữ "phường") với danh mục của đồ thị; dùng chung cho M3, M3N, M3T |

Mỗi phương pháp trong giai đoạn 1 chỉ chạy **một cấu hình**. Theo quy tắc của đề tài, một cấu hình là một lần thử quy trình, chưa đủ để kết luận phương pháp này hơn phương pháp kia; việc khảo sát các lựa chọn thiết kế của từng phương pháp thuộc giai đoạn sau.

### 4.2 Nguồn tri thức dạng văn bản

M1, M2, M3T và A1T dùng chung một bộ văn bản sinh bằng mẫu câu từ đồ thị chuẩn (phiên bản `text_v3`): 528 tài liệu, mỗi tài liệu mô tả một con đường, một hẻm hoặc một công trường, tổng cộng 468.971 ký tự, chia thành 646 đoạn không quá 1.500 ký tự. Mỗi tài liệu về một con đường nêu:

- loại chiều lưu thông và số làn;
- tổng chiều dài trong khu vực bản đồ;
- phường: "nằm trọn trong phường P" hoặc "đi qua các phường: P, Q", và các đoạn chạy dọc ranh giới;
- danh sách các đường giao với nó;
- từng đoạn giữa hai giao lộ liên tiếp, theo thứ tự dọc con đường, kèm độ dài và chiều lưu thông;
- các quy định cấm rẽ không điều kiện đối với ô tô khi xe đi từ con đường này.

Mỗi câu được sinh kèm danh sách cạnh của đồ thị mà nó mô tả, dùng để đo độ phủ bằng chứng. Văn bản là nguồn duy nhất của M2: đồ thị chuẩn được cố ý giấu khỏi M2, đúng theo thiết kế của đề cương.

Hai giới hạn của nguồn văn bản cần nêu rõ vì chúng ảnh hưởng đến kết quả của M1, M2, M3T và A1T:

- **Cạnh không tên** (đường nhánh nối, đoạn nối trong giao lộ) không thuộc tài liệu nào. 21 trong 100 câu L4 có bằng chứng chứa cạnh như vậy.
- **28 trong 64 quy định cấm rẽ không viết được thành câu** (chủ yếu là cấm quay đầu tại điểm không có đường nào khác để gọi tên). Cả 6 câu L4 có đáp án phụ thuộc cấm rẽ đều dựa trên quy định có trong văn bản.

### 4.3 Từng phương pháp

| Mã | Ngữ cảnh | Cách chọn nội dung | Cấu hình |
| --- | --- | --- | --- |
| M0 | Không có | – | Mốc sàn: mô hình chỉ dựa vào hiểu biết sẵn có |
| M1 | Các đoạn văn bản | Nhúng câu hỏi bằng bge-m3, lấy các đoạn gần nhất theo cosine | 30 đoạn đầu, cắt ở ngân sách |
| M2 | Ngữ cảnh do LightRAG 1.5.8 [12] tạo: thực thể, quan hệ và đoạn văn | LLM trích thực thể và quan hệ từ văn bản để dựng đồ thị; khi hỏi, LightRAG truy xuất ở chế độ "mix" | Gói văn bản 3.000 ký tự, không trích lặp; top-k 40 thực thể/quan hệ, 20 đoạn |
| M3 | Đồ thị con của đồ thị chuẩn, mỗi dòng một cạnh: `n1 -> n2 \| tên đường \| độ dài \| số làn \| phường` | Lấy các nút của đường (hoặc phường) được nêu trong câu hỏi và mọi nút cách chúng không quá 2 bước; cạnh gần được viết trước | 2 bước; nút mang mã cục bộ n1, n2...; kèm các dòng `CẤM: a -> b -> c` cho cấm rẽ nằm trọn trong đồ thị con |
| M3N | Như M3, nhưng nút được gọi bằng tên giao lộ, ví dụ `[Pasteur / Lê Lợi]` | Như M3 | Như M3 |
| M3T | Các tài liệu văn bản của bộ `text_v3` | Chọn theo đồ thị thay vì theo độ tương tự: tài liệu của đường được nêu, rồi các đường trong phường được nêu, rồi các đường giao với chúng | 2 bước theo quan hệ "giao với" |
| A1T | Các câu của bộ văn bản có mô tả cạnh bằng chứng của câu hỏi | Lấy trực tiếp từ bằng chứng (không tìm kiếm) | Mốc trần cho ngữ cảnh văn bản |
| A1G | Các cạnh bằng chứng, viết theo định dạng của M3 | Lấy trực tiếp từ bằng chứng | Mốc trần cho ngữ cảnh đồ thị |

M3, M3N và M3T là ba biến thể của cùng một ý: dùng cấu trúc đồ thị chuẩn để chọn ngữ cảnh. M3 và M3N khác nhau ở cách gọi tên nút; M3T giữ cách chọn theo đồ thị nhưng trình bày bằng văn bản, nên so với M1 nó chỉ khác ở cách chọn nội dung.

A1T và A1G là phép thử tách lỗi (ablation A1 của đề cương): khi bằng chứng đã nằm sẵn trong ngữ cảnh, mọi câu sai còn lại là do mô hình dùng thông tin sai chứ không do tìm thiếu.

### 4.4 Ngữ cảnh có chứa đủ bằng chứng không

Trước khi gọi mô hình, có thể tính ngay mỗi phương pháp dựa trên đồ thị đưa được đủ bằng chứng vào ngữ cảnh cho bao nhiêu câu (trong 100 câu mỗi dạng), và bao nhiêu ngữ cảnh bị cắt vì ngân sách.

| Dạng | M3 đủ / cắt | M3N đủ / cắt | M3T đủ / cắt | A1T đủ / cắt | A1G đủ / cắt |
| --- | --- | --- | --- | --- | --- |
| L1 | 99 / 11 | 93 / 14 | 100 / 10 | 100 / 0 | 100 / 0 |
| L2 | 73 / 29 | 68 / 43 | 68 / 15 | 100 / 8 | 100 / 0 |
| L3 | 94 / 12 | 90 / 46 | 57 / 2 | 100 / 0 | 100 / 0 |
| L4 | 36 / 66 | 25 / 95 | 17 / 34 | 79 / 0 | 100 / 0 |
| L5 | 11 / 84 | 7 / 86 | 22 / 84 | 85 / 53 | 90 / 10 |

Ba nhận xét rút ra từ bảng này, độc lập với mô hình trả lời:

- **Ngân sách 16.000 ký tự là giới hạn chính ở L4 và L5.** Vùng lân cận 2 bước quanh bốn con đường của hai đầu mút, hay toàn bộ một phường, không vừa ngân sách. Ngay cả ngữ cảnh "oracle" dạng văn bản cũng bị cắt ở 53 câu L5.
- **Cùng một nội dung, dạng đồ thị gọn hơn dạng văn bản.** Bằng chứng của một câu L5 dài trung vị 5.879 ký tự ở dạng đồ thị và 15.624 ký tự ở dạng văn bản.
- **Gọi nút bằng tên giao lộ làm dòng dài gấp đôi,** nên M3N bị cắt nhiều hơn M3 (L4: 95 so với 66 câu).

### 4.5 Mô hình và môi trường chạy

Kế hoạch của giai đoạn 1 là dùng Qwen2.5-7B-Instruct để trả lời, Qwen2.5-14B-Instruct để dựng chỉ mục LightRAG, đều phục vụ bằng vLLM trên máy chủ của đề tài. Tại thời điểm chạy, các dịch vụ GPU của đề tài không khởi động được do máy chủ dùng chung bị lệch phiên bản trình điều khiển GPU sau một lần cập nhật thư viện ngày 04/12/2026 (cần quản trị viên xử lý). Vòng này vì vậy dùng mô hình thay thế, được ghi là sai lệch trong đề cương thí nghiệm EXP-004:

| Vai trò | Dự kiến | Dùng trong vòng này |
| --- | --- | --- |
| Trả lời | Qwen2.5-7B-Instruct (vLLM) | Qwen3-32B, lượng tử hoá fp8, tắt chế độ suy nghĩ, trên máy chủ vLLM dùng chung |
| Dựng chỉ mục và truy vấn LightRAG | Qwen2.5-14B-Instruct | Qwen3-32B như trên |
| Nhúng | bge-m3 trên vLLM | bge-m3 chạy CPU (cosine tối thiểu 0,9998 so với bản đã lưu; 30 đoạn đầu trùng trung bình 29,9/30) |

Kết quả của vòng này không được đặt chung bảng với kết quả của mô hình khác. Vòng chạy với mô hình dự kiến sẽ được thực hiện khi máy chủ được sửa.

## 5. Độ đo đánh giá

Mọi độ đo đều do chương trình tính; không dùng LLM làm giám khảo. Mô hình trả lời bằng một đối tượng JSON theo định dạng của từng kiểu đáp án, và chương trình chấm so đáp án đó với đáp án chuẩn.

### 5.1 Độ chính xác

| Kiểu đáp án | Dùng ở | Điều kiện để tính là đúng | Điểm thành phần |
| --- | --- | --- | --- |
| Có/không | L1–L4 | Trùng đáp án chuẩn | – |
| Chữ cái phương án | L1, L4 | Trùng chữ cái | – |
| Tên đường, tên phường | L1–L5 | Trùng tên sau khi chuẩn hoá (chữ hoa/thường, khoảng trắng, tiền tố "đường", "phường"; tên đường viết không dấu cũng được chấp nhận) | – |
| Số đếm | L1, L4, L5 | Trùng chính xác | – |
| Độ dài (mét) | L1, L3, L4, L5 | Sai lệch không quá 10% so với đáp án chuẩn | – |
| Tập tên đường | L2, L3, L5 | Tập dự đoán trùng tập chuẩn (F1 = 1) | F1 của tập |
| Lộ trình | L4 | Dãy đường dự đoán đi được hợp lệ trên đồ thị từ điểm đầu đến điểm cuối, với độ dài không vượt quá 2% so với lộ trình hợp lệ ngắn nhất | Các đường đều có trong đồ thị; hợp lệ; vi phạm chiều hoặc cấm rẽ; tối ưu; độ dài nêu ra lệch không quá 10% |

Lộ trình được chấm trên đồ thị chứ không so chuỗi với đáp án chuẩn: chương trình tìm đường đi ngắn nhất bám theo đúng dãy tên đường mà mô hình nêu, có xét chiều lưu thông và cấm rẽ. Vì vậy một lộ trình khác đáp án chuẩn nhưng hợp lệ và dài tương đương vẫn được tính đúng. Trường hợp dãy đường chỉ đi được khi đi ngược chiều hoặc rẽ ở chỗ cấm được đếm riêng, vì đó là loại lỗi mà đề cương dự đoán cho đồ thị do LLM dựng.

Độ chính xác được báo cáo theo từng phương pháp và từng dạng câu hỏi, kèm khoảng tin cậy Wilson 95%. Với 100 câu mỗi dạng, khoảng tin cậy rộng khoảng ±10 điểm phần trăm quanh mức 50%, nên chỉ những chênh lệch lớn mới có ý nghĩa.

### 5.2 Độ phủ bằng chứng

Mỗi câu hỏi lưu tập cạnh bằng chứng. Độ phủ bằng chứng của một ngữ cảnh là tỉ lệ cạnh bằng chứng có mặt trong ngữ cảnh đó. Với ngữ cảnh đồ thị, một cạnh có mặt khi dòng mô tả nó nằm trong ngữ cảnh. Với ngữ cảnh văn bản, mỗi câu của văn bản được sinh ra kèm danh sách các cạnh mà nó mô tả, và một cạnh có mặt khi có ít nhất một câu như vậy trong ngữ cảnh.

Giới hạn đã biết: một con đường chỉ được nhắc tên trong câu của đường khác thì không được tính là có mặt.

### 5.3 Phân loại lỗi theo khâu

Mỗi câu trả lời sai được gán cho khâu hỏng đầu tiên, theo thứ tự:

```mermaid
flowchart LR
    A[Câu trả lời sai] --> B{Đọc được JSON<br/>đúng định dạng?}
    B -- không --> E1[Lỗi định dạng]
    B -- có --> C{Có ngữ cảnh?}
    C -- không, M0 --> E2[Không có ngữ cảnh]
    C -- có --> D{Nhận đúng thực thể<br/>trong câu hỏi?<br/>(M3, M3N, M3T)}
    D -- không --> E3[Lỗi liên kết thực thể]
    D -- có --> F{Độ phủ bằng chứng<br/>bằng 1?}
    F -- không --> E4[Lỗi tìm thông tin]
    F -- có --> E5[Lỗi dùng thông tin]
```

Hai mức ngữ cảnh "oracle" (A1, mục 4) đưa thẳng bằng chứng vào ngữ cảnh. Sai số còn lại ở hai mức này gần như toàn bộ là lỗi dùng thông tin (trừ số ít câu mà bằng chứng không vừa ngân sách hoặc không có trong văn bản), và là mức sàn để so với các phương pháp khác (RQ2).

### 5.4 Chi phí

Mỗi lần chạy ghi lại cho từng câu hỏi: số token đầu vào và đầu ra, số lần gọi LLM, thời gian trả lời. Với phương pháp cần dựng chỉ mục (M2), thời gian dựng, số lần gọi và số token dựng chỉ mục được ghi riêng. Tỉ lệ câu hỏi có ngữ cảnh bị cắt vì vượt ngân sách 16.000 ký tự cũng được báo cáo.

## 6. Kết quả

**Cách đọc các số liệu trong mục này.** Đây là kết quả thăm dò của một vòng chạy: mỗi phương pháp một cấu hình, một mô hình trả lời (Qwen3-32B, là mô hình thay thế, xem mục 4.5), 500 câu đều thuộc tập phát triển. Các con số cho biết quy trình chạy được từ đầu đến cuối và gợi ý chỗ cần đào sâu; chúng chưa đủ để kết luận phương pháp nào tốt hơn nói chung. Thí nghiệm mang mã EXP-004; đề cương thí nghiệm được viết trước khi chạy, và mọi bảng dưới đây do chương trình sinh từ tám lượt chạy (`experiments/EXP-004-phase1-round1/results/`).

### 6.1 Độ chính xác theo phương pháp và dạng câu hỏi

Tỉ lệ câu đúng (%), 100 câu mỗi dạng. Khoảng tin cậy Wilson 95% rộng khoảng ±10 điểm ở mỗi ô theo dạng và ±4 điểm ở cột tổng.

| Phương pháp | L1 | L2 | L3 | L4 | L5 | Cả 500 câu |
| --- | --- | --- | --- | --- | --- | --- |
| M0 – không ngữ cảnh | 45 | 19 | 11 | 29 | 15 | 23,8 |
| M1 – văn bản, tìm theo độ tương tự | 98 | 69 | 56 | 28 | 26 | 55,4 |
| M2 – LightRAG | 98 | 63 | 53 | 36 | 19 | 53,8 |
| M3 – đồ thị con, mã nút | 72 | 28 | 27 | 29 | 20 | 35,2 |
| M3N – đồ thị con, tên giao lộ | 72 | 35 | 39 | 31 | 13 | 38,0 |
| M3T – văn bản chọn theo đồ thị | 95 | 60 | 60 | 35 | 26 | 55,2 |
| A1T – oracle văn bản | 99 | 77 | 68 | 43 | 54 | 68,2 |
| A1G – oracle đồ thị | 79 | 61 | 68 | 40 | 33 | 56,2 |

Nhận xét:

- **Mốc sàn.** M0 đạt 45% ở L1 và 29% ở L4 chủ yếu nhờ các câu có/không và câu chọn một trong hai; ở các câu phải nêu tên, liệt kê hay tính toán, M0 gần như bằng 0 (ví dụ 0/10 ở độ dài đường, 0/12 ở liệt kê đường giao nhau). Mô hình không có sẵn tri thức chi tiết về mạng đường này.
- **Ba phương pháp dùng văn bản (M1, M2, M3T) ngang nhau** ở mức 54–55% trên cả bộ; so sánh từng cặp không cho thấy khác biệt (kiểm định McNemar: p từ 0,47 đến 1,0).
- **Hai phương pháp đưa đồ thị con (M3, M3N) thấp hơn rõ** (35–38%), dù ngữ cảnh của chúng chứa đủ bằng chứng thường xuyên hơn M1 (bảng 6.2).
- **L4 và L5 yếu ở mọi phương pháp,** kể cả hai mức oracle: không phương pháp thường nào vượt 36% ở L4 và 26% ở L5.

### 6.2 Ngữ cảnh có đủ bằng chứng không, và mô hình dùng nó thế nào

Bảng dưới gộp hai phép đo: số câu mà ngữ cảnh chứa đủ toàn bộ bằng chứng (trên 500), và trong số đó có bao nhiêu câu được trả lời đúng.

| Phương pháp | Số câu đủ bằng chứng | Đúng khi đủ bằng chứng | Tỉ lệ |
| --- | --- | --- | --- |
| M1 | 190 | 162 | 85% |
| M2 | 248 | 171 | 69% |
| M3 | 313 | 143 | 46% |
| M3N | 283 | 149 | 53% |
| M3T | 264 | 204 | 77% |
| A1T | 464 | 317 | 68% |
| A1G | 490 | 277 | 57% |

Số câu đủ bằng chứng theo từng dạng (trên 100):

| Phương pháp | L1 | L2 | L3 | L4 | L5 |
| --- | --- | --- | --- | --- | --- |
| M1 | 100 | 40 | 37 | 8 | 5 |
| M2 | 98 | 50 | 58 | 8 | 34 |
| M3 | 99 | 73 | 94 | 36 | 11 |
| M3N | 93 | 68 | 90 | 25 | 7 |
| M3T | 100 | 68 | 57 | 17 | 22 |
| A1T | 100 | 100 | 100 | 79 | 85 |
| A1G | 100 | 100 | 100 | 100 | 90 |

Nhận xét:

- **Tìm đủ và dùng đúng là hai việc khác nhau.** M3 đưa đủ bằng chứng cho 94 câu L3 nhưng chỉ đúng 27 câu trong số đó; M3T đưa đủ cho 57 câu và đúng 44. Tỉ lệ 85% của M1 cần đọc thận trọng: các câu M1 tìm đủ bằng chứng phần lớn là câu L1 và L2 dễ.
- **Cùng một bằng chứng, dạng văn bản được dùng tốt hơn dạng đồ thị** với mô hình này: A1T 68,2% so với A1G 56,2% trên cả bộ. Chênh lệch lớn nhất ở L1 (99 so với 79) và L5 (54 so với 33). Ví dụ, từ các dòng `n1 -> n2` mô hình không suy ra được "cả con đường là một chiều" (6/10), trong khi văn bản nói thẳng điều đó (10/10).
- **Nhưng có việc dạng đồ thị làm tốt hơn hẳn:** hỏi giao lộ thứ hai trên đường một chiều, A1G đúng 10/10 còn A1T đúng 0/10 (mô hình trả lời giao lộ thứ nhất); hỏi đường đầu tiên chuyển sang trên lộ trình, A1G 7/10, A1T 3/10. Thứ tự và chiều đi hiện rõ hơn trên các dòng cạnh có mũi tên.
- **Ngân sách cắt mất bằng chứng ở L4 và L5** với mọi phương pháp thường (mục 4.4); mọi ngữ cảnh của M1 và M2 đều chạm ngân sách.

### 6.3 Lỗi sinh ra ở khâu nào

Số câu sai theo khâu hỏng đầu tiên (trên 500 câu).

| Phương pháp | Số câu sai | Định dạng | Không ngữ cảnh | Liên kết thực thể | Tìm thông tin | Dùng thông tin |
| --- | --- | --- | --- | --- | --- | --- |
| M0 | 381 | 0 | 381 | 0 | 0 | 0 |
| M1 | 223 | 0 | 0 | 0 | 195 | 28 |
| M2 | 231 | 0 | 0 | 0 | 154 | 77 |
| M3 | 324 | 1 | 0 | 0 | 154 | 169 |
| M3N | 310 | 0 | 0 | 0 | 176 | 134 |
| M3T | 224 | 0 | 0 | 0 | 164 | 60 |
| A1T | 159 | 0 | 0 | 0 | 12 | 147 |
| A1G | 219 | 0 | 0 | 0 | 6 | 213 |

- **Lỗi của các phương pháp văn bản chủ yếu là tìm thiếu** (M1: 195/223); lỗi của M3 chia đôi giữa tìm thiếu và dùng sai.
- **Mức sàn của lỗi dùng thông tin cao:** ngay khi bằng chứng nằm sẵn trong ngữ cảnh, mô hình vẫn sai 147 câu (văn bản) và 213 câu (đồ thị). Các câu này tập trung ở việc phải đếm, cộng độ dài, lọc theo điều kiện hoặc ghép nhiều bước: cả hai mức oracle đúng 0/10 ở độ dài lộ trình (mô hình không cộng các đoạn), và chỉ 0–2/10 ở "bao nhiêu đường dài hơn ngưỡng".
- **Không có lỗi liên kết thực thể.** Khâu này chỉ được kiểm tra ở ba phương pháp có bước nhận diện thực thể (M3, M3N, M3T); ở các phương pháp khác, số 0 là do không có bước này. Câu hỏi v0.4 dùng đúng tên đường và tên phường của đồ thị (không qua bước viết lại bằng LLM), nên việc so khớp tên luôn thành công. Giai đoạn 1 vì vậy chưa đo được khâu này; muốn đo phải thêm câu hỏi dùng tên viết tắt, tên cũ hoặc sai dấu.
- **Lỗi định dạng gần như không có** (1 trong 4.000 câu trả lời: một lộ trình lặp tên một con đường đến hết giới hạn token). Không có câu trả lời nào là mã nút.

### 6.4 Lộ trình (L4)

Trong 100 câu L4 có 18 câu yêu cầu nêu cả lộ trình. Số lộ trình được chấm là hợp lệ và tối ưu (trên 18):

| | M0 | M1 | M2 | M3 | M3N | M3T | A1T | A1G |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Hợp lệ (đi được, đúng chiều, không rẽ ở chỗ cấm) | 1 | 0 | 3 | 0 | 0 | 1 | 6 | 4 |
| Hợp lệ và ngắn nhất (tính là đúng) | 1 | 0 | 2 | 0 | 0 | 1 | 5 | 4 |
| Đi được nhưng ngược chiều hoặc vi phạm cấm rẽ | 3 | 7 | 5 | 3 | 3 | 7 | 1 | 0 |

Các câu L4 dạng có/không và so sánh kéo điểm L4 lên mức 28–36%, gần mức đoán. Với câu phải tự dựng lộ trình, các phương pháp thường gần như không làm được (nhiều nhất 2/18 lộ trình đúng, ở M2); lỗi hay gặp nhất của các phương pháp văn bản là nêu một dãy đường có thật nhưng phải đi ngược chiều mới đi được (7/18 ở M1 và M3T).

### 6.5 Chi phí

Trung bình mỗi câu hỏi:

| Phương pháp | Token đầu vào | Token đầu ra | Số lần gọi LLM | Thời gian (giây) | Ngữ cảnh (ký tự) |
| --- | --- | --- | --- | --- | --- |
| M0 | 271 | 10 | 1 | 0,3 | 0 |
| M1 | 5.680 | 15 | 1 | 1,1 | 15.844 |
| M2 | 6.068 | 75 | 2 | 2,4 | 16.000 |
| M3 | 5.308 | 19 | 1 | 0,8 | 9.953 |
| M3N | 5.414 | 19 | 1 | 0,8 | 11.938 |
| M3T | 5.693 | 16 | 1 | 0,7 | 15.818 |
| A1T | 2.005 | 15 | 1 | 0,5 | 5.157 |
| A1G | 1.430 | 13 | 1 | 0,4 | 2.468 |

M2 còn có chi phí dựng chỉ mục một lần: 76 phút, 334 lần gọi LLM, khoảng 624 nghìn token đầu vào và 535 nghìn token đầu ra, cho ra một đồ thị 1.601 thực thể và 3.534 quan hệ. Các phương pháp khác không cần LLM để chuẩn bị. Thời gian trả lời của bảy phương pháp đầu được đo khi máy chủ đang đồng thời dựng chỉ mục, nên chỉ nên so tương đối.

Hai mức oracle cho thấy bằng chứng thật sự cần thiết gọn hơn nhiều so với ngữ cảnh mà các phương pháp đang đưa vào: khoảng 1.400–2.000 token so với 5.300–6.100 token.

### 6.6 Đối chiếu với các giả thuyết của đề cương thí nghiệm

| Giả thuyết nêu trước khi chạy | Kết quả vòng này |
| --- | --- |
| H1: M3, M3N, M3T chính xác hơn M1 và M2 ở L2 và L3 | Không được ủng hộ. M3 và M3N thấp hơn M1 rõ rệt ở cả hai dạng; M3T ngang M1 |
| H2: M2 không chính xác hơn M1 ở L3 và L4 | Phù hợp ở L3 (53 so với 56). Ở L4, M2 cao hơn M1 (36 so với 28) nhưng trong khoảng sai số |
| H3: mọi phương pháp thường đều dưới 50% ở L4 và L5 | Phù hợp |
| H4: M0 gần mức đoán | Phù hợp về định tính: M0 chỉ có điểm ở câu có/không và câu chọn; vòng này chưa tính mức đoán cố định để so trực tiếp |
| H5: với oracle, L1 và L2 trên 80%; lỗi còn lại ở L3–L5 là lỗi dùng thông tin | Phù hợp một phần: A1T đạt 99% ở L1 nhưng 77% ở L2; A1G chỉ 79% và 61%. Lỗi còn lại hầu hết là lỗi dùng thông tin (A1T 147/159, A1G 213/219; phần còn lại do bằng chứng bị cắt hoặc thiếu trong văn bản). Phần "lỗi tăng theo số bước" của giả thuyết chưa được kiểm tra |

## 7. Kết luận sơ bộ

Các kết luận dưới đây là sơ bộ, rút từ một vòng chạy với một mô hình thay thế và một cấu hình cho mỗi phương pháp. Chúng định hướng cho giai đoạn sau chứ chưa phải kết quả của luận văn.

### 7.1 RQ1 – Cách biểu diễn nào phù hợp với dạng câu hỏi nào

- Với câu hỏi thuộc tính (L1), văn bản mô tả gần như đủ: M1, M2, M3T và A1T đều đạt 95–99%.
- Với câu hỏi quan hệ kề nhau và suy luận theo chiều (L2, L3), ba phương pháp văn bản đạt 53–69%, đồ thị con dạng dòng cạnh chỉ đạt 27–39%. Điều này ngược với giả thuyết ban đầu rằng đưa thẳng đồ thị con sẽ tốt hơn.
- Tuy vậy, biểu diễn đồ thị có lợi thế ở những việc cần thứ tự và chiều đi (giao lộ kế tiếp, giao lộ thứ hai, đường đầu tiên chuyển sang) khi bằng chứng đủ gọn. Lợi thế của từng cách biểu diễn phụ thuộc vào loại thao tác mà câu hỏi đòi hỏi, không chỉ vào dạng L1–L5. Đây là căn cứ ban đầu cho hướng chọn cách biểu diễn theo câu hỏi ở RQ4.
- L4 và L5 chưa phương pháp nào giải được. Ở L5, ngân sách ngữ cảnh không chứa nổi một phường; ở L4, ngay cả khi được cho đúng các cạnh của lộ trình, mô hình chỉ nêu được lộ trình hợp lệ ở 4–6 trong 18 câu.

### 7.2 RQ2 – Lỗi sinh ra ở khâu nào

- Với các phương pháp văn bản, phần lớn lỗi là tìm thiếu bằng chứng (M1: 87% số câu sai). Với đồ thị con, khoảng một nửa lỗi là dùng sai dù bằng chứng có đủ.
- Phép thử oracle cho thấy mức trần hiện tại của mô hình khi đã có đủ bằng chứng chỉ là 68% (văn bản) và 56% (đồ thị). Phần còn lại là các thao tác mô hình làm không tốt trong một lần trả lời: đếm, cộng độ dài, lọc theo nhiều điều kiện, lần theo nhiều bước. Cải thiện việc tìm kiếm vì vậy không thể đưa độ chính xác vượt mức trần này; cần thêm cơ chế tính toán hoặc công cụ (hướng M4 của đề cương).
- Khâu liên kết thực thể chưa được kiểm tra trong vòng này vì câu hỏi dùng đúng tên của đồ thị.

### 7.3 RQ3 – Đồ thị do LLM dựng giữ được gì

- Về độ chính xác trả lời, M2 (LightRAG) ngang với tìm kiếm văn bản thông thường (53,8% so với 55,4%), với chi phí cao hơn: hai lần gọi LLM cho mỗi câu hỏi và 76 phút dựng chỉ mục.
- Ở các câu phải nêu lộ trình, M2 cho 5/18 dãy đường chỉ đi được khi đi ngược chiều hoặc rẽ ở chỗ cấm, tương tự M1 và M3T (7/18). Đồ thị của LightRAG không lưu chiều của quan hệ.
- Đối chiếu trực tiếp đồ thị của LightRAG với đồ thị chuẩn (mục 7.5) cho thấy quan hệ "giao với" và phường được giữ gần như trọn vẹn, còn chiều lưu thông và cấm rẽ mất khoảng một nửa.

### 7.4 Giới hạn của vòng này

- **Mô hình thay thế.** Kết quả là của Qwen3-32B ở chế độ không suy nghĩ; vòng chạy với Qwen2.5-7B theo kế hoạch còn nợ và có thể cho bức tranh khác.
- **Một cấu hình cho mỗi phương pháp.** Chưa khảo sát số đoạn truy xuất, kích thước đoạn, số bước của đồ thị con, định dạng trình bày đồ thị, hay ngân sách ngữ cảnh. Ví dụ, mọi ngữ cảnh M1 và M2 đều bị cắt ở 16.000 ký tự, và M3N bị cắt nhiều hơn M3 chỉ vì tên nút dài.
- **Bộ câu hỏi chưa được người duyệt** và toàn bộ thuộc tập phát triển.
- **Cỡ mẫu.** 100 câu mỗi dạng và 6–18 câu mỗi đặc tả; các chênh lệch dưới khoảng 15 điểm ở mức dạng câu hỏi không nên diễn giải.
- **Nguồn văn bản thiếu một phần tri thức của đồ thị** (cạnh không tên, 28 quy định cấm rẽ), nên so sánh văn bản với đồ thị ở L4 chưa hoàn toàn cùng tri thức.

### 7.5 Đối chiếu đồ thị của LightRAG với đồ thị chuẩn (A2)

Đồ thị mà LightRAG dựng từ bộ văn bản (1.601 thực thể, 3.534 quan hệ, vô hướng) được đối chiếu với đồ thị chuẩn bằng chương trình, không gọi mô hình. Tên được so khớp sau khi chuẩn hoá (chữ hoa/thường, tiền tố "Đường"). Mỗi con số dưới đây có định nghĩa đầy đủ trong `experiments/EXP-004-phase1-round1/results/a2_alignment.md`.

| Loại tri thức | Phép đo | Kết quả |
| --- | --- | --- |
| Thực thể đường | Con đường trong văn bản có thực thể cùng tên | 528/528 (100%) |
| | Con đường bị tách thành hơn một thực thể (ví dụ "Đường X" và "X") | 231/528 (44%) |
| | Thực thể không ứng với con đường nào | 860/1.601 (54%): 681 đoạn đường, 139 giao lộ, 28 phường, 12 loại khác |
| Quan hệ "giao với" | Cặp đường thông thường giao nhau trong đồ thị chuẩn có quan hệ tương ứng (độ phủ) | 775/776 (99,9%) |
| | Quan hệ giữa hai đường thông thường là đúng (độ chính xác) | 1.304/1.331 (98,0%) |
| Phường | Quan hệ đường–phường được giữ lại | 639/639 (100%) |
| | Quan hệ đường–phường không có trong lớp phường | 35/671 (5,2%) |
| Chiều lưu thông | Đoạn một chiều còn khôi phục được chiều từ tên hoặc mô tả của thực thể, quan hệ | 461/869 (53%) |
| | Đoạn một chiều bị ghi ngược chiều | 1/869 |
| Cấm rẽ | Quy định cấm rẽ còn được ghi trong mô tả nào đó | 17/36 (47%) |

Nhận xét sơ bộ cho RQ3:

- **Lớp "đường nào giao với đường nào" và "đường nào thuộc phường nào" được giữ gần như trọn vẹn** (95–100%).
- **Tri thức có hướng bị mất khoảng một nửa.** Đồ thị của LightRAG vô hướng; chiều lưu thông chỉ còn nằm trong lời văn mô tả, và 47% số đoạn một chiều không còn khôi phục được chiều. Hơn một nửa số quy định cấm rẽ không còn.
- **Thực thể bị phân mảnh:** 44% số con đường ứng với hơn một thực thể, nên thông tin về một con đường nằm rải ở nhiều nút.
- Các con số này so đồ thị trích được với nội dung của văn bản nguồn; chúng không phải độ chính xác trả lời. Việc mất chiều phù hợp với việc M2 không hơn M1 ở L3, nhưng vòng này chưa đủ để khẳng định quan hệ nhân quả.

### 7.6 Việc tiếp theo

1. Tác giả duyệt 100 câu hỏi theo phiếu duyệt và duyệt báo cáo này.
2. Chạy lại vòng này với Qwen2.5-7B khi máy chủ GPU được sửa.
3. Viết phương pháp luận của luận văn, rồi khảo sát các lựa chọn thiết kế của từng phương pháp trên tập phát triển (yêu cầu "mỗi phương pháp phải được cài đặt đủ tốt").
4. Mở rộng bộ câu hỏi và chia tập phát triển, tập kiểm tra; thêm câu hỏi kiểm tra khâu liên kết thực thể.

## Tài liệu tham khảo

*(Danh mục được đánh số lại khi báo cáo hoàn chỉnh; trong bản nháp, số trong ngoặc vuông là số của danh mục trong đề cương.)*

&#91;15\] G. Boeing. *OSMnx: New Methods for Acquiring, Constructing, Analyzing, and Visualizing Complex Street Networks.* Computers, Environment and Urban Systems 65, 2017.

&#91;53\] E. W. Dijkstra. *A Note on Two Problems in Connexion with Graphs.* Numerische Mathematik 1, 269–271, 1959.

&#91;12\] Z. Guo et al. *LightRAG: Simple and Fast Retrieval-Augmented Generation.* Findings of EMNLP 2025. arXiv:2410.05779.
