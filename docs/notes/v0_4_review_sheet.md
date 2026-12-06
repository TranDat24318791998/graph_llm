# Review sheet for benchmark v0.4: 100 questions

Drawn from the frozen `data/benchmark/v0.4/questions.jsonl` (sha256 `b78040d9...c725`): 20 questions per type, `random.Random(20261206).sample` over the questions of each type in file order, types taken in the order L1 to L5. The answer shown is the stored gold answer, computed by code from the reference graph (correct with respect to OSM, not the real world). Numbers with a tolerance are scored within that relative tolerance.

For each question, mark three criteria with Y or N and add a note where N:

- **C1 clear**: the question has one reading and says everything needed to answer it.
- **C2 natural**: the Vietnamese is natural and correct.
- **C3 answer fits**: the stored answer answers exactly what the question asks (form and content).

## L1

| Id | Question | Stored answer | C1 | C2 | C3 | Note |
| --- | --- | --- | --- | --- | --- | --- |
| `L1_is_oneway_003` | Trên đường Thi Sách, có phải xe chỉ được chạy theo một chiều trên toàn tuyến không? | có |  |  |  |  |
| `L1_is_oneway_008` | Có đúng là trên suốt đường Cao Bá Quát xe chỉ được chạy theo một chiều không? | có |  |  |  |  |
| `L1_is_oneway_009` | Cho tôi hỏi, đường Nguyễn Khắc Nhu là đường một chiều phải không? | không |  |  |  |  |
| `L1_is_ward_boundary_005` | Đường Yersin có đoạn nào chạy dọc theo ranh giới giữa hai phường không? | không |  |  |  |  |
| `L1_is_ward_boundary_007` | Ranh giới giữa hai phường nào đó có chạy dọc theo đường Nam Quốc Cang không? | không |  |  |  |  |
| `L1_length_over_001` | Có đúng là đường Hồ Tùng Mậu dài trên 100 mét trong khu vực bản đồ không? | có |  |  |  |  |
| `L1_length_over_002` | Trong khu vực bản đồ, chiều dài của đường Nguyễn Siêu có vượt quá 200 mét không? | có |  |  |  |  |
| `L1_length_over_005` | Đường 10A (phần trong khu vực bản đồ) có dài hơn 2000 mét không? | không |  |  |  |  |
| `L1_length_over_010` | Đường Nguyễn Thái Bình (phần trong khu vực bản đồ) có dài hơn 100 mét không? | có |  |  |  |  |
| `L1_length_value_002` | Đường Số 12 dài bao nhiêu mét, tính phần nằm trong khu vực bản đồ? | 63 (±10%) |  |  |  |  |
| `L1_length_value_005` | Tính theo tim đường, đường Đoàn Như Hài dài bao nhiêu mét trong khu vực bản đồ? | 222 (±10%) |  |  |  |  |
| `L1_length_value_010` | Đường Alexandre de Rhodes dài bao nhiêu mét, tính phần nằm trong khu vực bản đồ? | 317 (±10%) |  |  |  |  |
| `L1_longer_of_two_009` | Đường Nguyễn Văn Lạc và đường Phan Văn Hân, đường nào có tổng chiều dài trong khu vực bản đồ lớn hơn? | Phan Văn Hân |  |  |  |  |
| `L1_longer_of_two_010` | Trong khu vực bản đồ, đường nào dài hơn: đường Tôn Thất Thiệp hay đường Tôn Thất Đạm? | Tôn Thất Đạm |  |  |  |  |
| `L1_passes_ward_007` | Có đúng là đường Số 30 đi qua địa phận phường Khánh Hội không? Đường chạy dọc ranh giới của một phường cũng tính là đi qua phường đó. | có |  |  |  |  |
| `L1_ward_count_002` | Cho tôi biết số phường mà đường Huyền Trân Công Chúa đi qua trong khu vực bản đồ. Đường chạy dọc ranh giới của một phường cũng tính là đi qua phường đó. | 1 |  |  |  |  |
| `L1_ward_count_003` | Trong khu vực bản đồ, đường Võ Văn Kiệt đi qua bao nhiêu phường? Đường chạy dọc ranh giới của một phường cũng tính là đi qua phường đó. | 3 |  |  |  |  |
| `L1_ward_count_004` | Trong khu vực bản đồ, có bao nhiêu phường có đường Cây Điệp đi qua? Đường chạy dọc ranh giới của một phường cũng tính là đi qua phường đó. | 1 |  |  |  |  |
| `L1_ward_of_street_004` | Đường Tôn Đức Thắng nằm trọn trong phường nào? | Sài Gòn |  |  |  |  |
| `L1_ward_of_street_010` | Toàn bộ đường Nguyễn Văn Mai nằm trong một phường. Đó là phường nào? | Xuân Hòa |  |  |  |  |

## L2

| Id | Question | Stored answer | C1 | C2 | C3 | Note |
| --- | --- | --- | --- | --- | --- | --- |
| `L2_common_neighbours_005` | Có những đường nào giao với cả đường Bùi Viện lẫn đường Nguyễn Biểu (không tính hẻm và đường nội bộ)? | Trần Hưng Đạo |  |  |  |  |
| `L2_do_meet_006` | Đường Trần Nguyên Đán và đường Trần Khắc Chân có giao nhau hoặc nối trực tiếp với nhau không? | không |  |  |  |  |
| `L2_do_meet_008` | Hai đường Huyền Quang và Đinh Công Tráng có gặp nhau ở giao lộ nào không? | không |  |  |  |  |
| `L2_do_meet_010` | Có giao lộ nào giữa đường Phùng Khắc Khoan và đường Cây Điệp không? | không |  |  |  |  |
| `L2_meets_all_002` | Đi dọc đường Phan Liêm, tôi có gặp giao lộ với đủ cả ba đường sau không: đường Võ Thị Sáu, đường Huỳnh Khương Ninh và đường Điện Biên Phủ? | có |  |  |  |  |
| `L2_meets_all_004` | Đường Bến Vân Đồn, đường Hoàng Diệu và đường Tôn Đản có đều giao với đường Vĩnh Khánh không? | có |  |  |  |  |
| `L2_neighbours_010` | Đi dọc đường Mê Linh thì gặp giao lộ với những đường nào? Không tính hẻm và đường nội bộ. | Nguyễn Ngọc Phương; Phạm Viết Chánh; Trường Sa |  |  |  |  |
| `L2_neighbours_in_ward_001` | Đường Nguyễn Trãi giao với những đường nào có đi qua phường Cầu Ông Lãnh (không tính hẻm và đường nội bộ)? Đường chạy dọc ranh giới của một phường cũng tính là đi qua phường đó. | Cống Quỳnh; Nguyễn Cư Trinh; Nguyễn Cảnh Chân; Nguyễn Văn Cừ; Trần Đình Xu |  |  |  |  |
| `L2_neighbours_in_ward_002` | Chỉ xét các đường đi qua phường Khánh Hội: những đường nào trong số đó giao với đường Số 9? Không tính hẻm và đường nội bộ. Đường chạy dọc ranh giới của một phường cũng tính là đi qua phường đó. | Vĩnh Hội; Đường Số 1; Đường Số 13; Đường Tân Vĩnh; Đường số 37 |  |  |  |  |
| `L2_neighbours_in_ward_004` | Những đường nào vừa có giao lộ với đường Phạm Ngọc Thạch vừa đi qua địa phận phường Xuân Hòa? Bỏ qua hẻm và đường nội bộ. Đường chạy dọc ranh giới của một phường cũng tính là đi qua phường đó. | Nguyễn Thị Minh Khai; Nguyễn Đình Chiểu; Trần Cao Vân; Võ Thị Sáu; Võ Văn Tần; Điện Biên Phủ |  |  |  |  |
| `L2_neighbours_in_ward_007` | Hãy liệt kê các đường giao với đường Hàm Nghi và có đi qua phường Bến Thành, không kể hẻm và đường nội bộ. Đường chạy dọc ranh giới của một phường cũng tính là đi qua phường đó. | Huỳnh Thúc Kháng; Lê Lai; Lê Lợi; Nam Kỳ Khởi Nghĩa; Phan Bội Châu; Phan Chu Trinh; Phó Đức Chính; Trần Hưng Đạo; Võ Văn Kiệt |  |  |  |  |
| `L2_neighbours_in_ward_008` | Những đường nào vừa có giao lộ với đường Hai Bà Trưng vừa đi qua địa phận phường Tân Định? Bỏ qua hẻm và đường nội bộ. Đường chạy dọc ranh giới của một phường cũng tính là đi qua phường đó. | Bà Lê Chân; Cầu Kiệu; Hoàng Sa; Nguyễn Hữu Cầu; Nguyễn Văn Thủ; Nguyễn Đình Chiểu; Trần Quang Khải; Võ Thị Sáu; Đinh Công Tráng; Điện Biên Phủ |  |  |  |  |
| `L2_neighbours_in_ward_009` | Trong các đường đi qua phường Bến Thành, những đường nào giao với đường Nguyễn Thái Học? Không tính hẻm và đường nội bộ. Đường chạy dọc ranh giới của một phường cũng tính là đi qua phường đó. | Cầu Ông Lãnh; Lê Thị Hồng Gấm; Nguyễn Công Trứ; Nguyễn Thị Nghĩa; Phan Văn Trường; Phạm Ngũ Lão; Trần Hưng Đạo; Trịnh Văn Cấn; Võ Văn Kiệt |  |  |  |  |
| `L2_streets_at_junction_004` | Ngoài đường Số 7 và đường Số 8, những đường nào khác cũng đi qua hoặc bắt đầu từ giao lộ của hai đường này? Không tính hẻm và đường nội bộ. | Vĩnh Hội |  |  |  |  |
| `L2_streets_at_junction_008` | Tại giao lộ giữa đường Trần Khắc Chân và đường Nguyễn Hữu Cầu, còn có những đường nào khác cùng gặp nhau ở đó? Không tính hẻm và đường nội bộ. | Nguyễn Phi Khanh; Trần Quang Khải |  |  |  |  |
| `L2_streets_at_junction_009` | Ngoài đường Lý Chính Thắng và đường Nguyễn Thượng Hiền, những đường nào khác cũng đi qua hoặc bắt đầu từ giao lộ của hai đường này? Không tính hẻm và đường nội bộ. | Cách Mạng Tháng Tám; Nguyễn Phúc Nguyên; Võ Thị Sáu |  |  |  |  |
| `L2_streets_at_junction_010` | Hãy liệt kê các đường cùng đổ về giao lộ giữa đường Lương Hữu Khánh và đường Lê Lai, ngoài hai đường này. Bỏ qua hẻm và đường nội bộ. | Nguyễn Trãi |  |  |  |  |
| `L2_which_meets_005` | Chỉ một trong các đường sau giao với đường Nguyễn Phi Khanh: đường Tôn Đức Thắng, đường Nguyễn Văn Thủ, đường Lý Văn Phức, đường Nguyễn Đình Chiểu. Đó là đường nào? | Lý Văn Phức |  |  |  |  |
| `L2_which_not_meets_003` | Hãy chọn đường không giao với đường Lê Duẩn trong bốn đường sau: đường Nguyễn Huệ, đường Đinh Tiên Hoàng, đường Pasteur, đường Hai Bà Trưng. | Nguyễn Huệ |  |  |  |  |
| `L2_which_not_meets_008` | Ba trong bốn đường sau giao với đường Nguyễn Thị Minh Khai: đường Trương Định, đường Lê Lợi, đường Hoàng Sa, đường Nguyễn Thượng Hiền. Đường nào không giao với đường Nguyễn Thị Minh Khai? | Lê Lợi |  |  |  |  |

## L3

| Id | Question | Stored answer | C1 | C2 | C3 | Note |
| --- | --- | --- | --- | --- | --- | --- |
| `L3_can_drive_along_005` | Chỉ chạy trên đường một chiều Lê Thánh Tôn, xe đi từ chỗ gặp đường Phan Bội Châu đến chỗ gặp đường Phạm Hồng Thái thì có hợp lệ không? | có |  |  |  |  |
| `L3_can_drive_along_008` | Chiều lưu thông của đường một chiều Nguyễn Phi Khanh có phải là từ phía giao lộ với đường Trần Khắc Chân về phía giao lộ với đường Huyền Quang không? | không |  |  |  |  |
| `L3_length_between_002` | Trên đường một chiều Đồng Khởi, quãng đường từ giao lộ với đường Mạc Thị Bưởi đến giao lộ với đường Tôn Đức Thắng dài bao nhiêu mét? | 310 (±10%) |  |  |  |  |
| `L3_length_between_006` | Tôi chạy đúng chiều dọc đường một chiều Phùng Khắc Khoan, từ chỗ gặp đường Nguyễn Văn Thủ đến chỗ gặp đường Điện Biên Phủ. Tôi đã đi bao nhiêu mét? | 154 (±10%) |  |  |  |  |
| `L3_length_between_008` | Đường Lê Thánh Tôn là đường một chiều. Chạy đúng chiều trên đường này từ giao lộ với đường Chu Mạnh Trinh đến giao lộ với đường Thi Sách là bao nhiêu mét? | 305 (±10%) |  |  |  |  |
| `L3_length_between_010` | Trên đường một chiều Phan Liêm, quãng đường từ giao lộ với đường Võ Thị Sáu đến giao lộ với đường Huỳnh Khương Ninh dài bao nhiêu mét? | 165 (±10%) |  |  |  |  |
| `L3_next_on_oneway_001` | Tôi đang ở chỗ đường Trần Cao Vân gặp đường Phùng Khắc Khoan và muốn chạy dọc đường Phùng Khắc Khoan (đường một chiều) theo đúng chiều. Giao lộ đầu tiên tôi gặp sau đó là giao lộ với đường nào, không tính hẻm và đường nội bộ? | Nguyễn Đình Chiểu |  |  |  |  |
| `L3_next_on_oneway_003` | Tôi đang ở chỗ đường Đề Thám gặp đường Bùi Viện và muốn chạy dọc đường Bùi Viện (đường một chiều) theo đúng chiều. Giao lộ đầu tiên tôi gặp sau đó là giao lộ với đường nào, không tính hẻm và đường nội bộ? | Đỗ Quang Đẩu |  |  |  |  |
| `L3_next_on_oneway_010` | Trên đường một chiều Thi Sách, đi đúng chiều từ giao lộ với đường Lê Thánh Tôn, xe sẽ gặp đường nào trước tiên? Bỏ qua hẻm và đường nội bộ. | Cao Bá Quát |  |  |  |  |
| `L3_next_on_twoway_006` | Đường Mai Thị Lựu là đường hai chiều. Một xe chạy trên đường Mai Thị Lựu từ giao lộ với đường Nguyễn Đình Chiểu đến giao lộ với đường Nguyễn Văn Thủ rồi đi tiếp cùng hướng đó. Giao lộ tiếp theo xe gặp là giao lộ với đường nào? Không tính hẻm và đường nội bộ. | Điện Biên Phủ |  |  |  |  |
| `L3_oneway_entry_002` | Theo chiều xe chạy, điểm đầu của đường một chiều Đồng Khởi là giao lộ với những đường nào? Hãy liệt kê tất cả, kể cả khi đó là một vòng xoay hoặc công trường. Bỏ qua hẻm và đường nội bộ. | Nguyễn Du |  |  |  |  |
| `L3_oneway_entry_004` | Đường Thi Sách là đường một chiều. Theo chiều lưu thông, đường này bắt đầu từ giao lộ với đường nào? Nếu có nhiều đường gặp nhau ở đó (ví dụ tại một vòng xoay hoặc công trường), hãy liệt kê tất cả. Không tính hẻm và đường nội bộ. | Lê Thánh Tôn |  |  |  |  |
| `L3_oneway_entry_005` | Muốn chạy đúng chiều từ đầu đường một chiều Cao Bá Quát thì phải vào đường này từ giao lộ với những đường nào? Hãy liệt kê tất cả các đường gặp nhau ở đó, kể cả khi đó là một vòng xoay hoặc công trường. Không tính hẻm và đường nội bộ. | Thái Văn Lung |  |  |  |  |
| `L3_oneway_entry_007` | Theo chiều xe chạy, điểm đầu của đường một chiều Lý Tự Trọng là giao lộ với những đường nào? Hãy liệt kê tất cả, kể cả khi đó là một vòng xoay hoặc công trường. Bỏ qua hẻm và đường nội bộ. | Cách Mạng Tháng Tám; Lê Thị Riêng; Nguyễn Thị Nghĩa; Nguyễn Trãi; Phạm Hồng Thái |  |  |  |  |
| `L3_oneway_exit_002` | Đường Đồng Khởi là đường một chiều. Chạy đúng chiều đến hết đường này thì xe ra tới giao lộ với đường nào? Nếu có nhiều đường gặp nhau ở đó (ví dụ tại một vòng xoay hoặc công trường), hãy liệt kê tất cả. Không tính hẻm và đường nội bộ. | Tôn Đức Thắng |  |  |  |  |
| `L3_oneway_exit_003` | Tôi chạy đúng chiều trên đường Phùng Khắc Khoan (đường một chiều) cho đến cuối đường. Hãy liệt kê tất cả các đường gặp nhau ở cuối đường, kể cả khi đó là một vòng xoay hoặc công trường; không tính hẻm và đường nội bộ. | Điện Biên Phủ |  |  |  |  |
| `L3_oneway_exit_006` | Đường Cao Bá Quát là đường một chiều. Chạy đúng chiều đến hết đường này thì xe ra tới giao lộ với đường nào? Nếu có nhiều đường gặp nhau ở đó (ví dụ tại một vòng xoay hoặc công trường), hãy liệt kê tất cả. Không tính hẻm và đường nội bộ. | Công trường Lam Sơn; Hai Bà Trưng; Nguyễn Siêu |  |  |  |  |
| `L3_previous_on_oneway_004` | Xe đi đúng chiều trên đường một chiều Đỗ Quang Đẩu. Đường nào có giao lộ với đường Đỗ Quang Đẩu nằm liền trước giao lộ với đường Bùi Viện? Bỏ qua hẻm và đường nội bộ. | Phạm Ngũ Lão |  |  |  |  |
| `L3_previous_on_oneway_006` | Trên đường một chiều Lê Thánh Tôn, đi đúng chiều thì ngay trước khi tới giao lộ với đường Đồng Khởi, xe đi qua giao lộ với đường nào? Không tính hẻm và đường nội bộ. | Hai Bà Trưng |  |  |  |  |
| `L3_previous_on_oneway_010` | Xe đi đúng chiều trên đường một chiều Phan Chu Trinh. Đường nào có giao lộ với đường Phan Chu Trinh nằm liền trước giao lộ với đường Lê Thánh Tôn? Bỏ qua hẻm và đường nội bộ. | Nguyễn An Ninh |  |  |  |  |

## L4

| Id | Question | Stored answer | C1 | C2 | C3 | Note |
| --- | --- | --- | --- | --- | --- | --- |
| `L4_is_legal_002` | Tôi định lái ô tô từ chỗ đường Bà Huyện Thanh Quan gặp đường Điện Biên Phủ đến chỗ đường Hoàng Sa gặp đường Nam Kỳ Khởi Nghĩa, đi theo thứ tự: đường Bà Huyện Thanh Quan, rồi đường Lý Chính Thắng, rồi đường Nam Kỳ Khởi Nghĩa. Đi theo thứ tự các đường này thì có tuân thủ được đường một chiều và các biển cấm rẽ không? | không |  |  |  |  |
| `L4_is_legal_005` | Lộ trình sau có hợp lệ cho ô tô không, tức là không đi ngược chiều và không vi phạm biển cấm rẽ: từ giao lộ Bà Huyện Thanh Quan – Điện Biên Phủ, chạy lần lượt trên đường Bà Huyện Thanh Quan, rồi đường Sư Thiện Chiếu, rồi đường Nguyễn Thông, đến giao lộ Nguyễn Thông – Kỳ Đồng? | có |  |  |  |  |
| `L4_is_legal_007` | Xét lộ trình cho ô tô từ giao lộ giữa đường Lê Anh Xuân và đường Lý Tự Trọng tới giao lộ giữa đường Lê Văn Hưu và đường Nguyễn Du, đi lần lượt qua đường Lý Tự Trọng, rồi đường Trương Định, rồi đường Nguyễn Du. Lộ trình này có đi được đúng luật (đường một chiều, biển cấm rẽ) không? | không |  |  |  |  |
| `L4_return_longer_001` | So sánh hai tuyến ngắn nhất cho ô tô, đều tuân thủ đường một chiều và các biển cấm rẽ: tuyến đi từ giao lộ Điện Biên Phủ – Trương Quyền đến giao lộ Pasteur – Huỳnh Thúc Kháng, và tuyến về từ giao lộ Pasteur – Huỳnh Thúc Kháng đến giao lộ Điện Biên Phủ – Trương Quyền. Tuyến về có dài hơn tuyến đi từ 20% trở lên không? | không |  |  |  |  |
| `L4_route_and_length_003` | Ô tô cần đi từ giao lộ Bà Huyện Thanh Quan – Lý Chính Thắng đến giao lộ Lê Lai – Phạm Hồng Thái theo đường ngắn nhất, tuân thủ đường một chiều và các biển cấm rẽ. Xe lần lượt chạy trên những đường nào và tổng cộng bao nhiêu mét? | Bà Huyện Thanh Quan → Nguyễn Thị Minh Khai → Huyền Trân Công Chúa → Thủ Khoa Huân → Lê Thánh Tôn → Lê Anh Xuân → Phạm Hồng Thái (2620 m) |  |  |  |  |
| `L4_route_and_length_004` | Hãy cho biết tuyến ngắn nhất mà ô tô đi được, tuân thủ đường một chiều và các biển cấm rẽ, từ giao lộ Trương Định – Võ Văn Tần đến giao lộ Nam Kỳ Khởi Nghĩa – Nguyễn Du: danh sách các đường theo thứ tự đi và tổng chiều dài tính bằng mét. | Võ Văn Tần → Bà Huyện Thanh Quan → Nguyễn Thị Minh Khai → Nam Kỳ Khởi Nghĩa (1491 m) |  |  |  |  |
| `L4_route_and_length_009` | Lộ trình ngắn nhất cho ô tô từ giao lộ giữa đường Nguyễn Đình Chiểu và đường Đinh Tiên Hoàng tới giao lộ giữa đường Nguyễn Thị Minh Khai và đường Nam Kỳ Khởi Nghĩa, tuân thủ đường một chiều và các biển cấm rẽ, lần lượt chạy trên các đường nào, và dài bao nhiêu mét? | Nguyễn Đình Chiểu → Phạm Ngọc Thạch → Võ Văn Tần → Nam Kỳ Khởi Nghĩa (1352 m) |  |  |  |  |
| `L4_route_and_length_012` | Tôi lái ô tô từ chỗ đường Hồ Tùng Mậu gặp đường Võ Văn Kiệt đến chỗ đường Nguyễn Trãi gặp đường Tôn Thất Tùng. Hãy chỉ đường ngắn nhất mà vẫn tuân thủ đường một chiều và các biển cấm rẽ: nêu thứ tự các đường và tổng chiều dài bằng mét. | Hồ Tùng Mậu → Hàm Nghi → Lê Lai → Tôn Thất Tùng (1900 m) |  |  |  |  |
| `L4_route_and_length_014` | Lộ trình ngắn nhất cho ô tô từ giao lộ giữa đường Đinh Tiên Hoàng và đường Tôn Đức Thắng tới giao lộ giữa đường Pasteur và đường Nguyễn Đình Chiểu, tuân thủ đường một chiều và các biển cấm rẽ, lần lượt chạy trên các đường nào, và dài bao nhiêu mét? | Lê Duẩn → Hai Bà Trưng → Trần Cao Vân → Phạm Ngọc Thạch → Nguyễn Đình Chiểu (1416 m) |  |  |  |  |
| `L4_route_and_length_016` | Hãy cho biết tuyến ngắn nhất mà ô tô đi được, tuân thủ đường một chiều và các biển cấm rẽ, từ giao lộ Nguyễn Trãi – Tôn Thất Tùng đến giao lộ Đường Tân Vĩnh – Đường Số 9: danh sách các đường theo thứ tự đi và tổng chiều dài tính bằng mét. | Tôn Thất Tùng → Phạm Ngũ Lão → Nguyễn Thái Học → Cầu Ông Lãnh → Hoàng Diệu → Nguyễn Hữu Hào → Đường số 41 → Đường Tân Vĩnh (2617 m) |  |  |  |  |
| `L4_route_length_005` | Khoảng cách lái xe ngắn nhất, tuân thủ đường một chiều và các biển cấm rẽ, từ giao lộ giữa đường Tôn Thất Thiệp và đường Nguyễn Huệ tới giao lộ giữa đường Nguyễn Sơn Hà và đường Cao Thắng là bao nhiêu mét? | 2837 (±10%) |  |  |  |  |
| `L4_route_length_008` | Ô tô đi từ giao lộ Nguyễn Hữu Cầu – Trần Khắc Chân đến giao lộ Nguyễn Trung Trực – Lưu Văn Lang theo đường ngắn nhất, tuân thủ đường một chiều và các biển cấm rẽ, thì phải đi bao nhiêu mét? | 2787 (±10%) |  |  |  |  |
| `L4_route_uses_street_004` | Tôi lái ô tô từ chỗ đường Trần Quang Khải gặp đường Trần Khắc Chân đến chỗ đường Trần Quốc Thảo gặp đường Lý Chính Thắng theo đường ngắn nhất, tuân thủ đường một chiều và các biển cấm rẽ. Tôi có phải chạy trên đường Nguyễn Hữu Cầu không? Chỉ băng ngang qua đường Nguyễn Hữu Cầu thì không tính. | có |  |  |  |  |
| `L4_route_uses_street_006` | Ô tô đi từ giao lộ Hoàng Diệu – Lê Quốc Hưng đến giao lộ Tôn Thất Đạm – Võ Văn Kiệt theo đường ngắn nhất, tuân thủ đường một chiều và các biển cấm rẽ. Xe có đi một đoạn nào trên đường Ký Con không? | không |  |  |  |  |
| `L4_route_uses_street_010` | Lộ trình ngắn nhất cho ô tô, tuân thủ đường một chiều và các biển cấm rẽ, từ giao lộ giữa đường Lê Thị Hồng Gấm và đường Calmette tới giao lộ giữa đường Hàm Nghi và đường Nam Kỳ Khởi Nghĩa có gồm một đoạn trên đường Nguyễn Thái Học không? | không |  |  |  |  |
| `L4_street_count_001` | Tuyến đường ngắn nhất cho ô tô, tuân thủ đường một chiều và các biển cấm rẽ, từ giao lộ đường Nguyễn Thượng Hiền và đường Nguyễn Thị Minh Khai đến giao lộ đường Phan Bội Châu và đường Lưu Văn Lang lần lượt chạy trên tất cả bao nhiêu con đường (tính cả đường đầu và đường cuối, không tính các đường chỉ băng ngang qua)? | 6 |  |  |  |  |
| `L4_street_count_011` | Hãy đếm số con đường mà ô tô chạy trên (không tính các đường chỉ băng ngang qua) khi đi theo tuyến ngắn nhất, tuân thủ đường một chiều và các biển cấm rẽ, từ giao lộ Cao Bá Quát – Thi Sách đến giao lộ Nguyễn Thị Minh Khai – Đinh Tiên Hoàng. | 3 |  |  |  |  |
| `L4_which_is_shorter_001` | Ô tô đi từ giao lộ đường Pasteur và đường Nguyễn Đình Chiểu đến giao lộ đường Nguyễn Thị Minh Khai và đường Cao Thắng, tuân thủ đường một chiều và các biển cấm rẽ. Có hai cách đi: (a) đường Nguyễn Đình Chiểu, rồi đường Nguyễn Thượng Hiền, rồi đường Võ Văn Tần, rồi đường Cao Thắng; (b) đường Pasteur, rồi đường Điện Biên Phủ, rồi đường Phạm Ngọc Thạch, rồi đường Võ Văn Tần, rồi đường Cao Thắng. Cách nào ngắn hơn? | a |  |  |  |  |
| `L4_which_is_shorter_002` | Tôi lái ô tô từ chỗ đường Điện Biên Phủ gặp đường Lê Ngô Cát đến chỗ đường Trương Định gặp đường Tú Xương, tuân thủ đường một chiều và các biển cấm rẽ. Tôi nên chọn cách nào để quãng đường ngắn hơn: (a) đường Lê Ngô Cát, rồi đường Ngô Thời Nhiệm, rồi đường Trương Định; hay (b) đường Điện Biên Phủ, rồi đường Trương Định? | b |  |  |  |  |
| `L4_within_distance_009` | Ô tô có thể đi từ giao lộ đường Trương Hán Siêu và đường Đinh Tiên Hoàng đến giao lộ đường Lý Tự Trọng và đường Tôn Đức Thắng, tuân thủ đường một chiều và các biển cấm rẽ, bằng một lộ trình dài không quá 4000 mét không? | có |  |  |  |  |

## L5

| Id | Question | Stored answer | C1 | C2 | C3 | Note |
| --- | --- | --- | --- | --- | --- | --- |
| `L5_common_neighbour_count_002` | Số đường có giao lộ với đường Tôn Thất Tùng và cũng có giao lộ với đường Lương Hữu Khánh là bao nhiêu? Bỏ qua hẻm và đường nội bộ. | 4 |  |  |  |  |
| `L5_common_neighbour_count_005` | Có bao nhiêu đường giao với cả đường Hai Bà Trưng và đường Nguyễn Thượng Hiền? Không tính hẻm và đường nội bộ. | 5 |  |  |  |  |
| `L5_compare_wards_006` | Phường Cầu Ông Lãnh hay phường Tân Định có nhiều đường một chiều trên toàn tuyến hơn? Chỉ xét các đường nằm trọn trong mỗi phường, không kể hẻm và đường nội bộ. | Tân Định |  |  |  |  |
| `L5_compare_wards_010` | Chỉ tính các đường nằm trọn trong từng phường, không tính hẻm và đường nội bộ: phường nào có tổng chiều dài đường lớn hơn, phường Khánh Hội hay phường Sài Gòn? | Sài Gòn |  |  |  |  |
| `L5_count_by_direction_004` | Phường Sài Gòn có bao nhiêu đường hai chiều trên toàn tuyến (kể cả đường đôi có dải phân cách), nếu chỉ tính các đường nằm trọn trong phường và không tính hẻm, đường nội bộ? | 18 |  |  |  |  |
| `L5_count_by_direction_007` | Hãy đếm số đường hai chiều trên toàn tuyến (kể cả đường đôi có dải phân cách) trong các đường nằm trọn trong phường Cầu Ông Lãnh. Bỏ qua hẻm và đường nội bộ. | 7 |  |  |  |  |
| `L5_count_by_direction_008` | Chỉ xét các đường nằm trọn trong phường Sài Gòn (không tính hẻm và đường nội bộ): trong đó có mấy đường một chiều trên toàn tuyến? | 4 |  |  |  |  |
| `L5_count_in_ward_meeting_006` | Hãy đếm số đường đi qua phường Tân Định và có giao lộ với đường Nguyễn Văn Giai. Bỏ qua hẻm, đường nội bộ và chính đường Nguyễn Văn Giai. Đường chạy dọc ranh giới của một phường cũng tính là đi qua phường đó. | 4 |  |  |  |  |
| `L5_count_in_ward_meeting_016` | Chỉ xét các đường đi qua phường Tân Định, không tính hẻm, đường nội bộ và chính đường Đặng Dung: có mấy đường giao với đường Đặng Dung? Đường chạy dọc ranh giới của một phường cũng tính là đi qua phường đó. | 3 |  |  |  |  |
| `L5_count_longer_than_003` | Phường Bến Thành có bao nhiêu đường dài trên 100 mét, nếu chỉ tính các đường nằm trọn trong phường và không tính hẻm, đường nội bộ? | 31 |  |  |  |  |
| `L5_count_longer_than_004` | Hãy đếm số đường nằm trọn trong phường Xuân Hòa có chiều dài lớn hơn 300 mét. Bỏ qua hẻm và đường nội bộ. | 7 |  |  |  |  |
| `L5_count_longer_than_005` | Có bao nhiêu đường vừa nằm trọn trong phường Cầu Ông Lãnh vừa dài hơn 100 mét, không kể hẻm và đường nội bộ? | 9 |  |  |  |  |
| `L5_count_longer_than_006` | Có bao nhiêu đường vừa nằm trọn trong phường Cầu Ông Lãnh vừa dài hơn 200 mét, không kể hẻm và đường nội bộ? | 8 |  |  |  |  |
| `L5_count_longer_than_009` | Chỉ xét các đường nằm trọn trong phường Xuân Hòa (không tính hẻm và đường nội bộ): có mấy đường dài quá 100 mét? | 13 |  |  |  |  |
| `L5_count_longer_than_010` | Hãy đếm số đường nằm trọn trong phường Sài Gòn có chiều dài lớn hơn 800 mét. Bỏ qua hẻm và đường nội bộ. | 4 |  |  |  |  |
| `L5_shared_by_wards_004` | Hãy liệt kê các đường vừa đi qua phường Xuân Hòa vừa đi qua phường Bến Thành, kể cả đường chạy dọc ranh giới hai phường. Không tính hẻm và đường nội bộ. | Cách Mạng Tháng Tám; Nam Kỳ Khởi Nghĩa; Nguyễn Thị Minh Khai; Trương Định |  |  |  |  |
| `L5_shared_by_wards_005` | Những đường nào đi qua cả phường Xuân Hòa và phường Tân Định? Không tính hẻm và đường nội bộ. Đường chạy dọc ranh giới của một phường cũng tính là đi qua phường đó. | Cầu Kiệu; Hai Bà Trưng; Hoàng Sa; Nguyễn Đình Chiểu; Võ Thị Sáu; Điện Biên Phủ |  |  |  |  |
| `L5_total_length_001` | Chỉ xét các đường nằm trọn trong phường Tân Định (không tính hẻm và đường nội bộ): tổng chiều dài của chúng là bao nhiêu mét? | 9132 (±10%) |  |  |  |  |
| `L5_total_length_005` | Tổng chiều dài của tất cả các đường nằm trọn trong phường Cầu Ông Lãnh là bao nhiêu mét? Không tính hẻm và đường nội bộ. | 4323 (±10%) |  |  |  |  |
| `L5_two_way_neighbours_002` | Trong các đường giao với đường Số 28 (không tính hẻm và đường nội bộ), có bao nhiêu đường cho phép xe đi hai chiều trên toàn tuyến, kể cả đường đôi có dải phân cách? | 7 |  |  |  |  |
