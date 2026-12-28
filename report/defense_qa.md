# 50 câu hỏi phản biện và câu trả lời ngắn (bảo vệ Thực tập 2)

Tài liệu ôn tập cho buổi bảo vệ. Mọi con số lấy từ báo cáo Thực tập 2 (thí nghiệm EXP-004). Câu trả lời viết ở ngôi "em", đủ ngắn để nói trong 20 đến 40 giây.

Ba câu dễ vấp nhất: câu 1 (vai trò của trợ lý AI), câu 31 (M0 đạt 45%), câu 28 (kiểm định McNemar).

---

## A. Đề tài và đóng góp

**1. Phần nào em tự làm, phần nào do trợ lý AI làm?**
Em thiết kế thí nghiệm, đặt các quy tắc dựng đồ thị và định nghĩa câu hỏi, quyết định các ngoại lệ, duyệt mẫu 100 câu hỏi và diễn giải kết quả. Trợ lý lập trình (Claude) hỗ trợ viết mã, viết 250 mẫu câu tiếng Việt theo đặc tả, rà soát 935 phiếu đồ thị và viết hai chương trình tính lại đáp án. Báo cáo ghi rõ điều này, và ghi rõ phần chưa có người kiểm tra độc lập: phiếu rà soát đồ thị và 400 câu hỏi còn lại. Đó là phần việc số 1 trong kế hoạch.

**2. Đề tài chỉ so sánh các cách có sẵn, vậy đóng góp của luận văn là gì?**
RQ1 đến RQ3 là phần chẩn đoán; đóng góp phương pháp là RQ4: một phương pháp chọn cách biểu diễn theo từng câu hỏi, chính xác hơn hoặc rẻ hơn cách đơn lẻ tốt nhất. Ngoài ra còn hai sản phẩm dùng lại được: bộ câu hỏi tiếng Việt trên mạng đường có đáp án và bằng chứng tính bằng chương trình, và cách đo riêng tri thức có hướng bị mất khi LLM dựng đồ thị.

**3. "So sánh có kiểm soát" nghĩa là kiểm soát cái gì?**
Giữ cố định nguồn tri thức (một đồ thị chuẩn), mô hình trả lời, lời nhắc, định dạng đáp án, ngân sách ngữ cảnh và tham số sinh. Chỉ phần ngữ cảnh đưa vào lời nhắc thay đổi. Nhờ đó chênh lệch kết quả quy được cho cách biểu diễn chứ không phải cho dữ liệu hay mô hình khác nhau.

**4. Em đã kiểm soát được trọn vẹn chưa?**
Chưa. Mọi ngữ cảnh đều sinh từ một đồ thị, nhưng lời văn và danh sách cạnh chưa chứa cùng một tập dữ kiện: lời văn nêu sẵn chiều của cả tuyến, tổng chiều dài, danh sách đường giao, phường; danh sách cạnh không có các dòng đó và không phân biệt đường đôi với đường một chiều. Ngược lại lời văn thiếu cạnh không tên và 28 trong 64 quy định cấm rẽ. Vòng sau em sẽ định nghĩa "cùng tri thức" theo tập dữ kiện.

**5. Vậy em có kết luận "văn bản tốt hơn đồ thị" không?**
Không. Chênh lệch M1 (55,4%) so với M3 (35,2%) lẫn cả khác biệt nội dung lẫn khác biệt cách viết. Cặp duy nhất chỉ đổi đúng một yếu tố là M1 và M3T (đổi cách chọn nội dung), và hai cách này ngang nhau (55,4% và 55,2%).

**6. Vì sao chọn mạng lưới đường mà không phải một đồ thị tri thức khác?**
Ba lý do: có sẵn đồ thị từ OpenStreetMap để làm mốc; đáp án của mọi câu hỏi tính được bằng chương trình nên kiểm chứng được; và đây là bài toán có thật mà LLM còn làm kém (MapEval: không mô hình nào vượt 67%). Mạng đường còn có tri thức có hướng (đường một chiều, cấm rẽ), là loại thông tin dễ mất khi chuyển sang văn bản.

**7. Đã có Google Maps, làm hệ hỏi đáp về đường để làm gì?**
Mục tiêu không phải làm ứng dụng chỉ đường. Mạng đường là môi trường thí nghiệm để trả lời câu hỏi chung: khi tri thức vốn là đồ thị thì nên đưa cho LLM dưới dạng nào. Nó được chọn vì cho phép kiểm chứng đáp án một cách khách quan.

**8. Đề tài của em khác gì MapEval hay MapQA?**
Các bộ đó chấm mô hình hoặc thử một đến hai hướng tiếp cận, bằng tiếng Anh. Đề tài của em giữ cố định tri thức và so sánh nhiều cách biểu diễn trong cùng điều kiện, ghi bằng chứng cho từng câu hỏi để tách lỗi tìm khỏi lỗi dùng thông tin, và câu hỏi bằng tiếng Việt.

**9. Bốn câu hỏi nghiên cứu là gì?**
RQ1: cách biểu diễn nào chính xác nhất cho từng dạng câu hỏi, với chi phí bao nhiêu. RQ2: khi sai, do không tìm được thông tin hay có mà không dùng được. RQ3: đồ thị do LLM tự dựng giữ được gì, nhất là chiều lưu thông. RQ4: có phương pháp nào tốt hơn hoặc rẻ hơn cách đơn lẻ tốt nhất không.

**10. "Kết quả thăm dò" nghĩa là gì?**
Mỗi cách mới chạy một cấu hình, với một mô hình thay thế, trên 500 câu đều thuộc tập phát triển, mỗi lượt chạy một lần. Kết quả dùng để kiểm tra quy trình chạy được từ đầu đến cuối và hình thành giả thuyết, chưa dùng để kết luận cách nào hơn cách nào.

---

## B. Khái niệm nền

**11. RAG là gì?**
RAG bổ sung tri thức bên ngoài cho LLM lúc trả lời: tài liệu được chia đoạn, mỗi đoạn được mã hóa thành véc-tơ, các đoạn gần câu hỏi nhất theo độ tương tự cosine được đưa vào lời nhắc. Phần đó gọi là ngữ cảnh.

**12. Graph RAG khác RAG thế nào?**
Graph RAG tổ chức tri thức thành đồ thị thực thể và quan hệ để việc truy xuất đi theo liên kết giữa các thông tin. Có hai nhánh: LLM tự dựng đồ thị từ văn bản (GraphRAG, LightRAG, HippoRAG 2), và lấy đồ thị con từ một đồ thị có sẵn (G-Retriever, SubgraphRAG). Trong đề tài, nhánh đầu là M2, nhánh sau là M3.

**13. LightRAG hoạt động thế nào?**
Khi dựng chỉ mục, LLM trích thực thể và quan hệ từ từng đoạn văn bản rồi gộp các mục trùng. Khi hỏi, hệ thống truy xuất ở hai mức, chi tiết (thực thể) và khái quát (quan hệ, chủ đề), rồi ghép mô tả thực thể, mô tả quan hệ và một số đoạn văn gốc thành ngữ cảnh. Đồ thị của nó vô hướng. Em dùng bản 1.5.8, chế độ kết hợp, 40 thực thể và quan hệ, 20 đoạn.

**14. Trong đồ thị của em, nút và cạnh là gì? Vì sao là đa đồ thị có hướng?**
Nút là giao lộ hoặc điểm cụt, có tọa độ. Cạnh là một đoạn đường có hướng, mang tên đường, chiều dài, cấp đường, số làn. Đường một chiều là một cạnh theo chiều được phép; đường hai chiều là hai cạnh ngược nhau. Là đa đồ thị vì giữa hai nút có thể có hơn một đoạn đường, nên cạnh được định danh bằng (nút đầu, nút cuối, chỉ số).

**15. Thành phần liên thông mạnh là gì, vì sao phải lấy nó?**
Là phần đồ thị mà từ nút nào cũng đi được đến mọi nút khác theo đúng chiều. Lấy thành phần lớn nhất để mọi câu hỏi lộ trình đều có đáp án. Bước này bỏ 116 nút và 148 cạnh, phần lớn là các đoạn bị cắt ở mép vùng.

**16. Vì sao cấm rẽ không xử lý bằng cách xóa cạnh? Thuật toán Dijkstra của em khác gì bản chuẩn?**
Cấm rẽ cấm một dãy cạnh liên tiếp (từ đoạn a rẽ sang đoạn b), không cấm một cạnh riêng lẻ; xóa cạnh sẽ cấm luôn các lối đi hợp lệ khác. Em chạy Dijkstra trên các trạng thái có ghi những cạnh vừa đi qua và bỏ những bước chuyển hoàn thành một dãy bị cấm. Trọng số vẫn không âm nên kết quả vẫn là đường ngắn nhất trong các đường hợp lệ.

**17. Độ phủ bằng chứng là gì?**
Mỗi câu hỏi có một tập cạnh bằng chứng, là các cạnh mà chương trình dùng để tính ra đáp án. Độ phủ bằng chứng là tỉ lệ các cạnh đó có mặt trong ngữ cảnh. Độ phủ bằng 1 nghĩa là ngữ cảnh chứa đủ bằng chứng.

**18. Phân biệt lỗi tìm thông tin và lỗi dùng thông tin.**
Câu sai mà độ phủ nhỏ hơn 1 được gọi là lỗi tìm thông tin; câu sai dù độ phủ bằng 1 được gọi là lỗi dùng thông tin. Mỗi câu sai được gán cho khâu hỏng đầu tiên theo thứ tự: định dạng, không có ngữ cảnh, liên kết thực thể, tìm thông tin, dùng thông tin.

**19. F1 của tập là gì? Vì sao phải F1 bằng 1 mới tính là đúng?**
Với đáp án là một tập tên đường, độ chuẩn xác là phần dự đoán đúng trên tổng dự đoán, độ phủ là phần đúng trên tổng đáp án, F1 là trung bình điều hòa của hai số đó. Câu hỏi "những đường nào" chỉ đúng khi liệt kê đủ và không thừa, nên em tính đúng khi F1 bằng 1 và vẫn giữ F1 làm điểm thành phần. Ví dụ M3 chỉ trùng khít 5/60 câu nhưng F1 trung bình 0,50.

**20. bge-m3 là gì, vì sao chọn?**
Là mô hình nhúng đa ngôn ngữ mã nguồn mở, cho véc-tơ dày 1.024 chiều, hỗ trợ tiếng Việt. Em dùng nó để nhúng 646 đoạn văn bản và câu hỏi cho M1, và làm mô hình nhúng của LightRAG.

---

## C. Đồ thị chuẩn

**21. Vì sao em tự giản lược đồ thị thay vì dùng cách mặc định của OSMnx?**
Cách mặc định nối cả những đoạn khác tên vào một cạnh: trên một bản chụp thử có 45 tổ hợp tên bị nối chung, làm sai chiều dài và danh sách đường giao của 56 con đường. Em giữ lại nút khi các cạnh tại đó khác nhau về tên, cấp đường, chiều, số làn và một số thuộc tính khác, hoặc khi nút thuộc một quy định cấm rẽ. Kết quả không còn cạnh nào mang nhiều tên.

**22. "Đóng băng" dữ liệu nghĩa là gì, để làm gì?**
OpenStreetMap thay đổi hằng ngày. Em tải một lần (24/11/2026), lưu kèm mã kiểm SHA-256, chương trình từ chối ghi đè và kiểm tra mã kiểm mỗi lần đọc. Muốn dữ liệu mới thì phải tạo mã định danh mới. Nhờ vậy mọi kết quả tái lập được và mọi cách biểu diễn dùng đúng cùng một đồ thị.

**23. Nếu OpenStreetMap sai so với thực tế thì sao?**
"Đáp án đúng" trong đề tài nghĩa là đúng theo dữ liệu đã đóng băng. Phép so sánh giữa các cách không bị ảnh hưởng vì mọi cách dùng chung một nguồn. Khi dữ liệu có dấu hiệu lệch, em không sửa mà ghi lại và loại con đường đó khỏi câu hỏi (21 đường). Việc đối chiếu một mẫu với thực địa là việc chưa làm.

**24. Hai con đường "giao nhau" được định nghĩa thế nào? Vì sao không gộp các nút gần nhau thành giao lộ?**
Hai đường giao nhau khi cùng đến một giao lộ. Giao lộ là nhóm nút nối với nhau bằng cạnh ngắn trong giao lộ: cạnh vòng xoay, cạnh nối không tên dài không quá 80 m, đoạn cắt qua đường đôi không quá 40 m, cạnh có tên không quá 12 m. Em không gộp theo khoảng cách vì khi đó một cây cầu vượt qua một con đường sẽ bị coi là giao lộ. Ví dụ: Công trường Quách Thị Trang là 16 nút nhưng là một giao lộ của tám con đường.

**25. Đường đôi có dải phân cách được xử lý thế nào?**
OpenStreetMap vẽ đường đôi thành hai tuyến một chiều song song. Em xếp một cạnh một chiều vào nhóm "một bên của đường đôi" khi trong vòng 40 m có một cạnh một chiều khác của cùng con đường chạy ngược hướng. Nhờ đó Nguyễn Huệ hay Lê Lợi là đường hai chiều, đúng với cách hiểu thông thường. Chiều dài tính theo tim đường: cạnh hai chiều và cạnh đường đôi tính một nửa.

**26. Các ngưỡng 200 m, 80 m, 40 m, 12 m lấy từ đâu?**
Em chọn và kiểm tra trên vùng này qua phiếu rà soát; chúng chưa được kiểm chứng trên vùng khác, và báo cáo ghi đây là một giới hạn. Với ngưỡng gán phường, em có thử độ nhạy: đổi 3 m thành 2 m làm 4 đường đổi tập phường, đổi thành 5 m làm 3 đường đổi.

**27. Cấm rẽ theo giờ được xử lý thế nào?**
Có 64 quy định vô điều kiện được áp dụng khi tìm đường. 220 quy định theo giờ không được áp dụng vì câu hỏi không nêu giờ; thay vào đó câu hỏi lộ trình nào có đáp án đi qua một quy định theo giờ thì bị loại (khoảng 30% cặp điểm).

---

## D. Thống kê và cách chấm

**28. Kiểm định McNemar là gì, vì sao dùng nó?**
Hai cách biểu diễn được đo trên cùng 500 câu hỏi nên dữ liệu ghép cặp. McNemar chỉ xét các câu mà hai cách cho kết quả khác nhau: số câu A đúng B sai so với số câu A sai B đúng. Nếu hai số này lệch nhau nhiều hơn mức ngẫu nhiên thì hai cách khác nhau có ý nghĩa. Kiểm định cho hai mẫu độc lập không phù hợp vì bỏ qua tính ghép cặp.

**29. Con số "±10 điểm" và "±4 điểm" đến từ đâu?**
Từ khoảng tin cậy Wilson 95% cho một tỉ lệ. Nửa độ rộng không vượt quá khoảng 1,96 nhân căn của 0,25/n: khoảng 10 điểm phần trăm khi n = 100 (mỗi dạng), khoảng 4 điểm khi n = 500 (cả bộ). Vì vậy chênh lệch dưới khoảng 15 điểm ở mức dạng câu hỏi em không diễn giải.

**30. Em so sánh nhiều cặp, có hiệu chỉnh gì không? Các câu hỏi có độc lập không?**
Có 28 cặp cách biểu diễn; các giá trị p là của từng kiểm định riêng lẻ. Những khác biệt em nêu là có ý nghĩa đều có p < 0,001 nên vẫn đứng vững sau hiệu chỉnh Bonferroni (ngưỡng khoảng 0,0018). Các câu hỏi không độc lập: 80 câu L3 hỏi trên 17 đường một chiều, 100 câu L5 trên 6 phường, nên khoảng tin cậy thực tế rộng hơn. Luận văn sẽ phân tích có tính đến nhóm câu hỏi.

**31. M0 không có ngữ cảnh mà sao đạt 45% ở L1, và 29% ở L4, còn cao hơn M1 (28%)?**
Do các câu có/không và câu chọn phương án đoán được. Mức đoán khoảng 33% ở L1 và 25% ở L4 (18% trên cả bộ). Ở các câu phải nêu tên, liệt kê hay tính toán, M0 gần bằng 0, ví dụ 0/10 ở độ dài đường và 0/12 ở liệt kê đường giao. Ở L4, 50 trong 100 câu là câu có/không hoặc chọn phương án, nên điểm L4 của mọi cách đều gần mức đoán; chênh 1 điểm giữa M0 và M1 không có ý nghĩa.

**32. Lộ trình được chấm thế nào? Sao không so với đáp án chuẩn?**
Chương trình tìm trên đồ thị đường đi ngắn nhất bám theo đúng dãy tên đường mà mô hình nêu, có xét chiều và cấm rẽ. Câu trả lời đúng khi đi được hợp lệ và không dài hơn lộ trình ngắn nhất quá 2%. Không so chuỗi vì có thể có lộ trình khác đáp án chuẩn nhưng hợp lệ và dài tương đương.

**33. Chiều dài mô hình nêu có được tính không? Ngưỡng 10% và 2% lấy từ đâu?**
Chiều dài mô hình nêu không tham gia quyết định đúng sai của câu lộ trình, chỉ ghi thành nhãn phụ; nếu tính thì gần như không câu nào đúng vì mô hình hầu như không cộng đúng các đoạn. Hai ngưỡng 10% (độ dài) và 2% (lộ trình) là đề xuất ban đầu, sẽ được khảo sát kỹ hơn trong luận văn.

**34. Vì sao không dùng LLM làm giám khảo?**
Đáp án ở đây có dạng xác định (có/không, tên, số, tập, lộ trình) nên chương trình chấm được chính xác và tái lập được. LLM giám khảo thêm một nguồn sai số và thiên lệch khó kiểm soát, không cần thiết khi đã có đáp án tính từ đồ thị.

**35. Năm giả thuyết viết trước khi chạy để làm gì, kết quả ra sao?**
Viết trước để không diễn giải kết quả theo hướng có lợi sau khi đã thấy số. H1 (đồ thị con hơn văn bản ở L2, L3): không được ủng hộ. H2 (M2 không hơn M1 ở L3, L4): chưa kết luận được. H3 (mọi cách dưới 50% ở L4, L5): được ủng hộ. H4 (M0 gần mức đoán): chưa kết luận được, vì M0 cao hơn mức đoán ở L1 và L5. H5: vế đầu (L1, L2 trên 80% với ngữ cảnh lý tưởng) không được ủng hộ.

---

## E. Bộ câu hỏi

**36. Một "đặc tả câu hỏi" gồm những gì? Câu hỏi được tạo ra thế nào?**
Một đặc tả gồm các ô trống (đường, phường, ngưỡng), điều kiện hợp lệ, hàm tính đáp án và hàm tính bằng chứng. Chương trình liệt kê toàn bộ ứng viên hợp lệ trên đồ thị, lấy mẫu phân tầng với hạt giống cố định, rồi điền vào một trong năm mẫu câu tiếng Việt viết sẵn. Có 50 đặc tả và 250 mẫu câu.

**37. Vì sao không dùng LLM để viết lại câu hỏi cho tự nhiên hơn?**
Hai bộ câu hỏi thử trước đó có dùng LLM viết lại; em bỏ vì LLM có thể làm lệch nghĩa và làm bộ câu hỏi không tái lập được. Với mẫu câu viết sẵn và soát trước, bộ v0.4 dựng lại giống nhau từng byte. Cái giá là khoảng 15 đến 20% câu trong mẫu em duyệt đọc chưa tự nhiên.

**38. Vì sao phải lấy mẫu phân tầng?**
Để đáp án không lệch. Ví dụ câu có/không lấy một nửa "có", một nửa "không"; câu liệt kê chia theo số phần tử của đáp án. Nếu không, một mô hình luôn trả lời "không" có thể đạt điểm cao một cách giả tạo.

**39. Làm sao em tin đáp án là đúng?**
Bốn lớp: kiểm thử đơn vị trên bản đồ nhỏ dựng tay mà đáp án kiểm được bằng mắt; kiểm tra tự động ở mỗi lần dựng; tính lại đáp án của cả 500 câu bằng hai chương trình viết riêng từ đặc tả, không đọc mã sinh câu hỏi; và soát câu chữ cả 500 câu. Bản đầu khớp 499/500, câu lệch làm lộ ra một quy ước đo chưa viết ra; sau khi ghi quy ước, bản cuối khớp 500/500.

**40. Vì sao chỉ hỏi được 236 đường và 6 phường?**
Từ 291 đường thường, trừ 21 đường bị loại khi rà soát, 17 đường trùng tên, 16 cầu và đường dẫn lên cầu, và Công trường Lam Sơn. Phường thì chỉ hỏi những phường có ít nhất 90% chiều dài đường nằm trong vùng bản đồ, vì nếu phường bị cắt thì đáp án chỉ đúng cho một phần của nó.

**41. Vì sao chỉ có 18 câu phải tự nêu lộ trình trong 100 câu L4?**
Mỗi dạng gồm nhiều kiểu câu để đo cùng một nội dung ở nhiều mức khó: L4 có 40 câu có/không, 22 câu số, 10 câu tên đường, 10 câu chọn phương án và 18 câu lộ trình. Em thừa nhận 18 câu là ít, nên khác biệt một vài câu giữa các cách không nên diễn giải; khi mở rộng bộ câu hỏi số này sẽ tăng.

---

## F. Các cách biểu diễn và thiết lập

**42. Đã có đồ thị chuẩn rồi, sao M2 lại để LLM dựng lại đồ thị từ văn bản?**
Trong thực tế Graph RAG thường chỉ có văn bản, không có đồ thị sẵn. Em cố ý giấu đồ thị chuẩn khỏi M2 và cho nó văn bản sinh từ chính đồ thị đó, nên đo được chính xác LLM giữ được gì và mất gì khi dựng lại (RQ3). Đây là thiết kế có chủ ý, không phải sự thừa.

**43. M3, M3N và M3T khác nhau thế nào, sinh ra để làm gì?**
Cả ba dùng cấu trúc đồ thị chuẩn để chọn ngữ cảnh quanh thực thể trong câu hỏi. M3 viết đồ thị con thành danh sách cạnh với mã nút; M3N thay mã nút bằng tên giao lộ, để đo ảnh hưởng của cách gọi tên nút; M3T giữ cách chọn theo đồ thị nhưng trình bày bằng văn bản, để so với M1 chỉ khác ở cách chọn nội dung.

**44. A1T và A1G là gì? Chỉ đạt 68% và 56%, đó có phải mức trần của mô hình không?**
Là hai ngữ cảnh chỉ gồm bằng chứng của câu hỏi, dạng văn bản và dạng đồ thị, để tách lỗi: khi bằng chứng đã có sẵn thì câu sai không còn do tìm thiếu. Đó không phải mức trần: mô hình phải trả lời ngay bằng JSON, không được giải thích, chế độ suy nghĩ tắt; A1T còn thiếu bằng chứng ở 36 câu. Câu sai tập trung ở đếm, cộng độ dài, lọc và lần nhiều bước.

**45. Vì sao dùng Qwen3-32B thay cho mô hình dự kiến? Ảnh hưởng gì đến kết luận?**
Kế hoạch là Qwen2.5-7B để trả lời và Qwen2.5-14B để dựng chỉ mục. Lúc chạy, dịch vụ GPU riêng của đề tài không khởi động được do máy chủ dùng chung bị lệch phiên bản trình điều khiển GPU, nên em dùng Qwen3-32B đang chạy sẵn và ghi là sai lệch so với bản mô tả thí nghiệm. Kết quả vòng này sẽ không gộp với kết quả của mô hình dự kiến; mô hình nhỏ hơn có thể cho bức tranh khác.

**46. Ngân sách 16.000 ký tự: vì sao tính bằng ký tự, như vậy có công bằng không?**
Em chọn ký tự cho đơn giản ở vòng đầu, và thừa nhận chưa công bằng. Một token ứng với khoảng 2,0 ký tự của danh sách cạnh nhưng 2,9 ký tự của lời văn. Ngân sách cũng chỉ là mức trần: lời văn dùng gần hết 16.000 ký tự, đồ thị con trung bình dùng 10.000 đến 11.900. Luận văn sẽ tính ngân sách theo token.

---

## G. Đọc kết quả

**47. M3 đưa đủ bằng chứng nhiều hơn M1 (313 so với 190 câu), sao kết quả lại thấp hơn?**
Tìm đủ và dùng đúng là hai việc khác nhau: tỉ lệ đúng trên các câu đủ bằng chứng là 46% ở M3 so với 85% ở M1. Với danh sách cạnh, mô hình phải tự tổng hợp dữ kiện mức con đường từ nhiều dòng, và danh sách cạnh còn thiếu một số dữ kiện (không đánh dấu đường đôi, không nêu quy ước tim đường). Cũng cần lưu ý các câu M1 tìm đủ phần lớn là câu L1, L2 dễ.

**48. M1 đúng 115 câu dù ngữ cảnh thiếu bằng chứng. Thước đo của em có vấn đề không?**
Có, đo theo cạnh là thước đo chặt. Ba nguyên nhân: một câu văn tổng hợp đã chứa đáp án mà không cần từng cạnh; câu có/không và câu chọn phương án đoán được; và lời nhắc cho phép dùng tri thức sẵn có (24 trong 115 câu này M0 cũng đúng). Vì vậy số "lỗi tìm thông tin" là cận trên, và vòng sau em sẽ đo bằng chứng theo dữ kiện.

**49. M2 ngang M1, vậy Graph RAG không có ích? Con số 53% chiều lưu thông đo thế nào?**
Chưa kết luận được như vậy. Ngữ cảnh mà LightRAG đưa cho mô hình chủ yếu vẫn là lời văn (39% mô tả thực thể, 36% mô tả quan hệ, 25% đoạn gốc), nên M2 ở vòng này gần với một cách chọn văn bản khác; cùng một mô hình vừa dựng đồ thị vừa trả lời cũng là điểm chưa đo. Con số 53% đo bằng so khớp chuỗi: văn bản nguồn luôn viết "xe chỉ được đi từ A về B", và một đoạn được tính là còn khôi phục được chiều khi cụm đó còn xuất hiện trong mô tả của thực thể hoặc quan hệ (461/869 đoạn). Mất chiều vì đồ thị LightRAG vô hướng.

---

## H. Kế hoạch

**50. M4 sẽ làm thế nào? Nếu M4 thắng ở mọi dạng thì RQ4 còn ý nghĩa không?**
M4 để LLM gọi các hàm tính toán trên đồ thị chuẩn (đường đi ngắn nhất, các đường kề, đếm và lọc theo phường); phần khó chuyển sang việc hiểu câu hỏi và gọi đúng hàm với đúng tham số. Em sẽ so M4 với nhánh cho mô hình suy luận từng bước. Trước khi xây phương pháp cho RQ4, em đo khoảng cải thiện còn lại giữa lựa chọn lý tưởng và mốc tốt nhất; nếu khoảng này nhỏ, ví dụ M4 vừa chính xác nhất vừa rẻ nhất, em chuyển sang hướng dự phòng: cải thiện việc LLM dựng đồ thị bằng cách trích theo khuôn có chiều và kiểm tra chiều của quan hệ. Tập kiểm tra chỉ dùng một lần cho kết quả báo cáo.
