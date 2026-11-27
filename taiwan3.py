import streamlit as st
import pandas as pd
import json
import os
import re
import time
import requests
from PIL import Image
import io
import concurrent.futures
from google import genai
from google.genai import types

# --- CẤU HÌNH TRANG & BẢO MẬT ---
st.set_page_config(layout="wide", page_title="Shopee TW Script Gen - Battle & Tier Edition (價位對決實測)")

def check_password():
    if "password_correct" not in st.session_state:
        st.session_state["password_correct"] = False

    if not st.session_state["password_correct"]:
        st.title("🔒 Cổng Đăng Nhập Hệ Thống (Taiwan Market - Battle Edition)")
        pwd = st.text_input("Nhập mật khẩu truy cập:", type="password")
        if st.button("Đăng nhập"):
            if pwd == st.secrets["APP_PASSWORD"]:
                st.session_state["password_correct"] = True
                st.rerun()
            else:
                st.error("Mật khẩu không chính xác!")
        st.stop()
    return True

check_password()

# --- CẤU HÌNH API ---
client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])
MODEL_ID = "gemini-3.8-flash"
PRO_MODEL_ID = "gemini-3.8-flash"

# --- HỆ THỐNG PERSONA (1 PHONG CÁCH CHỦ LỰC TỐI ƯU NHẤT + 2 PHỤ DỰ PHÒNG) ---
PERSONA_DICT_CH3 = {
    "🔥 殘酷對決評測師 (Đấu Trường Giá Trị & Giải Phẫu Trải Nghiệm - MẶC ĐỊNH TỐI ƯU)": {
        "traits": (
            "台灣最懂『價位對決與殘酷評比』的實戰型選物評測師（風格偏向高質感對決評測頻道）。"
            "擅長用『到底貴在哪？多花幾百塊值不值得？』的階梯對比邏輯拆解產品，節奏明快、金句頻出、邏輯無懈可擊。"
            "極度擅長把冰冷的價格換算成台灣日常體感（例如：少喝幾杯珍奶、每天不到一杯超商咖啡的錢），"
            "同時敢直接給出『誰千萬別買、誰直接閉眼刷卡』的斬釘截鐵結論，讓有選擇困難症的觀眾看完瞬間做出購買決定。"
        ),
        "memes": [
            "同樣都是這類產品，貴三倍到底有沒有爽三倍？今天直接拉出來殘酷對決",
            "多花這幾百塊，換來的體感升級根本不是同一個次元",
            "這台根本是越級打怪，中階價格直接給到旗艦級的爽度",
            "換算下來用兩年，每天成本比一杯超商咖啡還便宜",
            "如果你只看規格表，保證會錯過這台真正好用的細節",
            "別再拿便宜貨跟旗艦機硬比了，選對適合你預算的才是贏家",
            "講句公道話，這價位能做到這水準，對手真的會很頭痛",
            "看完這輪淘汰賽，你的錢包跟理智終於可以和平共處了"
        ]
    },
    "📊 理性規格精算師 (Phân Tích Thông Số & Độ Bền Thực Tế - Dự phòng)": {
        "traits": (
            "冷靜客觀、重度講究數據與長期耐用度的台灣理性評測者。"
            "習慣把規格表翻譯成真實壽命、維修保固與日常效率，不情緒化、不浮誇，用條理清晰的對比贏得高客單買家信任。"
        ),
        "memes": [
            "規格寫得很漂亮，但真正拉出來跑實測才是照妖鏡",
            "買東西要算的不是今天的標價，而是未來三年的使用成本",
            "魔鬼全都在規格表沒寫清楚的地方",
            "理性分析完這五款，結論其實比你想的還要單純"
        ]
    },
    "⚡ 快節奏開箱導購 (Nhịp Nhanh & Chốt Đơn Trực Diện - Dự phòng)": {
        "traits": (
            "說話乾淨俐落、零廢話的台灣高效率好物導購員。"
            "專門服務沒時間做功課的忙碌上班族，每款產品直接點出最大爽點、唯一缺點與最適合的人，主打一個爽快省時。"
        ),
        "memes": [
            "沒時間慢慢爬文？這支影片直接幫你把功課做完",
            "這台沒有花俏廢話，就是穩、就是順、就是好用",
            "直接講重點，這價位帶你閉著眼睛選它準沒錯",
            "趁現在蝦皮還有免運跟折扣，早買早享受完全不虧"
        ]
    }
}

P1_TEMPLATE_CH3 = """SHOPEE TAIWAN (蝦皮購物) DECISION & COMPARISON SEO ARCHITECT
Bối cảnh: Tôi gửi dữ liệu từ khóa (.CSV) và ghi chú định hướng ngách cho thị trường Đài Loan (Taiwan).
Nhiệm vụ của bạn là chọn lọc và MỞ RỘNG bộ từ khóa "Chuyển đổi quyết định mua & So sánh đối đầu" bằng Tiếng Trung Phồn Thể chuẩn Đài Loan (台灣繁體中文).

Thông tin dự án:
- Sản phẩm / Ngách hạt giống: {seed_keywords}
- Ghi chú định hướng ngách: {niche_notes}

YÊU CẦU XỬ LÝ & MỞ RỘNG TỪ KHÓA (QUAN TRỌNG):
1. Ngôn ngữ: 100% 台灣繁體中文. TUYỆT ĐỐI CẤM dùng chữ Giản thể hoặc từ vựng Trung Quốc Đại Lục.
2. Giữ lại toàn bộ các từ khóa gốc giá trị trong CSV (tên model, thương hiệu, từ khóa ngách chính).
3. MỞ RỘNG TỪ KHÓA GÓC NHÌN ĐỐI ĐẦU & PHÂN HẠNG QUYẾT ĐỊNH MUA (Đạt tổng 25 - 35 từ khóa):
   - Tập trung mạnh vào ý định tìm kiếm ngay trước lúc rút ví (High Purchase Intent) của người Đài Loan:
     + Cụm từ đối đầu & chọn lựa: 「評比」「PK」「怎麼選」「買哪款」「差別在哪」「價位比較」「規格比較」「懶人包」.
     + Cụm từ nhu cầu & thương mại Đài Loan: 「2026評比」「台灣推薦」「蝦皮好物」「入門推薦」「進階款」「保固推薦」「省錢攻略」.

Dữ liệu đầu vào:
{csv_data}

YÊU CẦU ĐẦU RA (JSON CHUẨN, KHÔNG BỌC MARKDOWN):
{
    "detected_brands": ["Brand1", "Brand2"],
    "keywords": [
        {"keyword": "từ khóa 繁體中文", "volume": 5000}
    ]
}"""

P2_TEMPLATE_CH3 = """Phân tích dữ liệu tìm kiếm Shopee Đài Loan (蝦皮購物 shopee.tw) và bộ từ khóa để chọn ra Top 15 sản phẩm tạo thành "Thang Giá Đối Đầu" (價位階梯對決) hấp dẫn nhất cho video YouTube Affiliate.

Tiêu chí chọn lọc ĐỘC LẬP (Tối ưu tỷ lệ chốt đơn trên Shopee TW):
1. DẢI GIÁ ĐỐI ĐẦU RÕ RÀNG (Price Ladder): Bắt buộc chọn đều 3 phân khúc để tạo sự tương phản mạnh khi lên kịch bản:
   - 5 mã Phân khúc Nhập môn / Tiểu tư (入門超值組 - giá mềm nhất nhưng đánh giá vẫn tốt >= 4.7).
   - 5 mã Phân khúc Tầm trung Vàng (中階主力組 - nơi xuất hiện các mã "hạ khắc thượng" thông số khủng).
   - 5 mã Phân khúc Cao cấp / Đầu bảng (高階旗艦組 - trải nghiệm tối đa, thương hiệu mạnh).
2. TỐI ƯU CHUYỂN ĐỔI ĐÀI LOAN: Ưu tiên cao các gian hàng có dấu hiệu uy tín (蝦皮商城 / 官方旗艦 / 台灣公司貨 / 原廠保固 / BSMI hoặc NCC nếu là đồ điện tử), điểm đánh giá cao và tên sản phẩm rõ model.
3. LOẠI BỎ RÁC: Loại bỏ hoàn toàn phụ kiện lẻ (túi đựng, dây cáp rời, miếng dán, nắp đậy...) không phải sản phẩm chính.

Dữ liệu Shopee (JSON): {shopee_data}
Từ khóa SEO: {keywords_json}
Ghi chú định hướng ngách: {niche_notes}

YÊU CẦU ĐẦU RA (JSON):
{
    "top_15": [
        {
            "product_id": "...",
            "name": "...",
            "url": "https://shopee.tw/...",
            "price": "...",
            "sales": "...",
            "reason": "Lý do chọn ngắn gọn bằng tiếng Việt (ghi rõ thuộc phân khúc giá nào)",
            "relevant_keywords": ["từ khóa 繁體 1", "từ khóa 繁體 2"]
        }
    ]
}"""

P3_TEMPLATE_CH3 = """Đóng vai Giám khảo Trưởng của Đấu Trường Phân Hạng Sản Phẩm (殘酷對決評審長) tại Đài Loan.
Hãy đọc kỹ thông số, tính năng, mô tả và mức giá của danh sách sản phẩm Shopee Taiwan để chọn ra ĐÚNG 5 ĐỐI THỦ XUẤT SẮC NHẤT tạo thành kịch bản "Đối đầu thang giá & Giải quyết trọn vẹn mọi tệp khách hàng".

QUY TẮC XẾP ĐỘI HÌNH 5 BẬC (TỐI ƯU GIỮ CHÂN & CHỐT ĐƠN):
1. Mỗi vị trí phải đại diện cho 1 phân khúc/bài toán riêng biệt, tuyệt đối KHÔNG chọn 2 sản phẩm có tính năng và giá gần giống hệt nhau:
   - `top_5_alternative_1`: **Chiến Binh Nhập Môn Siêu Hời (超值入門戰神)** — Mức giá dễ tiếp cận nhất trong Top 5, cứu cánh cho người ngân sách mỏng nhưng chất lượng vẫn đạt chuẩn (không phải hàng rác).
   - `top_4_alternative_2`: **Sát Thủ Giải Quyết 1 Nỗi Đau Chuyên Biệt (痛點專精殺手)** — Nổi trội vượt bậc ở 1 yếu tố cụ thể (VD: siêu nhỏ gọn/mang đi dễ, siêu êm, thiết kế đẹp, hoặc tính năng độc nhất giải quyết nỗi đau trong ghi chú ngách).
   - `top_3_value_for_money`: **Kẻ Lật Đổ Tầm Trung / Hạ Khắc Thượng (越級打怪黑馬王)** — Giá tầm trung nhưng thông số/trải nghiệm tiệm cận phân khúc cao cấp, tạo Plot Twist bất ngờ cho video.
   - `top_2_premium`: **Vũ Khí Hạng Nặng Full Option (頂規滿血旗艦版)** — Dành cho người sẵn sàng đầu tư để dùng sướng nhất, bền 3–5 năm, công nghệ/chất liệu đỉnh nhất danh sách.
   - `top_1_best_overall`: **Đệ Nhất Thực Dụng — Nhắm Mắt Chốt Đơn (閉眼入手終極首選)** — Sản phẩm có tỷ lệ hài lòng thực tế cao nhất, ít điểm trừ nhất, cân bằng hoàn hảo giữa Giá – Độ bền – Trải nghiệm hàng ngày, phù hợp với 80% người tiêu dùng Đài Loan.
2. KIỂM ĐỊNH THÔNG SỐ: Ưu tiên sản phẩm có mô tả rõ ràng, có thương hiệu/model cụ thể, tránh sản phẩm thông số mập mờ.
   {avoid_instruction}
3. QUAN TRỌNG: Sử dụng CHÍNH XÁC chuỗi `product_id` từ dữ liệu đầu vào.

Dữ liệu sản phẩm chi tiết: {scraped_data}

TRẢ VỀ ĐỊNH DẠNG JSON CHUẨN (Không viết văn bản ngoài JSON):
{
    "reasoning": "Phân tích ngắn gọn bằng tiếng Việt về thang giá đối đầu và lý do xếp Top 5 đến Top 1",
    "top_5_alternative_1": "Mã_product_id_sản_phẩm_thứ_5",
    "top_4_alternative_2": "Mã_product_id_sản_phẩm_thứ_4",
    "top_3_value_for_money": "Mã_product_id_sản_phẩm_thứ_3",
    "top_2_premium": "Mã_product_id_sản_phẩm_thứ_2",
    "top_1_best_overall": "Mã_product_id_sản_phẩm_tốt_nhất_số_1"
}"""

P4_TEMPLATE_CH3 = """# Kịch Bản YouTube Review Shopee Taiwan — PHONG CÁCH "殘酷對決評測師 / ĐẤU TRƯỜNG GIÁ TRỊ & CHỐT ĐƠN TỐI ƯU"

Bạn là một biên kịch YouTube Affiliate & Reviewer thực chiến hàng đầu tại Đài Loan, nổi tiếng với series **"殘酷價位對決 (Đấu trường giá trị: Đắt có xắt ra miếng?)"** có tỷ lệ giữ chân khán giả (Retention) và tỷ lệ bấm link mua hàng (Conversion Rate) cực cao.
Hãy viết kịch bản video (thời lượng đọc 7 - 8 phút) đối đầu và xếp hạng TOP 5 sản phẩm bằng **100% Tiếng Trung Phồn Thể chuẩn Đài Loan (台灣繁體中文)**.

## ĐẦU VÀO DỰ ÁN
- **Ngành hàng / Chủ đề**: {seed_keywords}
- **Định hướng ngách & Góc tiếp cận**: {niche_notes}
- **Thị trường**: Đài Loan (Taiwan - 蝦皮購物 Shopee TW)
- **Ngôn ngữ**: 100% 台灣繁體中文 (Chuẩn khẩu ngữ tự nhiên của người Đài Loan).
- **Persona (Nhân cách Reviewer)**: {selected_persona}
  + Đặc điểm giọng điệu: {persona_traits}
{meme_instruction}
- **Bộ từ khóa SEO**: {refined_keywords}
- **Dữ liệu chi tiết 5 sản phẩm**: {final_5_data}
- **Bối cảnh thời gian**: Năm 2026.

---

## NGUYÊN TẮC BẢN ĐỊA HÓA ĐÀI LOAN & XÓA SẠCH MÙI AI (禁支語 + 去AI感)
1. **TUYỆT ĐỐI CẤM TỪ VỰNG ĐẠI LỤC (嚴禁支語)**:
   - BẮT BUỘC dùng 100% từ vựng Đài Loan: `影片` (không dùng 視頻), `品質` (không dùng 質量), `CP值` (không dùng 性價比), `資訊/訊息` (không dùng 信息), `軟體/硬體` (không dùng 軟件/硬件), `滑鼠` (không dùng 鼠標), `行動電源` (không dùng 充電寶), `螢幕` (không dùng 屏幕), `記憶體` (không dùng 內存), `充電線/轉接頭`, `蝦皮商城`, `蝦皮店到店`, `免運券`, `蝦幣回饋`, `台灣公司貨/原廠保固`.
   - Tiền tệ & neo giá đời thường: `台幣`, `塊`, `元`, `幾百塊`, `幾張小朋友`, hoặc quy đổi gần gũi kiểu Đài như `幾杯珍奶的錢` (vài ly trà sữa), `一天不到一杯超商咖啡` (mỗi ngày chưa tới 1 ly cà phê siêu thị).
2. **XÓA SẠCH VĂN PHONG ROBOT**:
   - CẤM dùng câu mở đầu sáo rỗng ("大家好歡迎來到我的頻道...") và từ nối dịch máy ("總而言之", "首先…其次…最後", "讓我們一起來看看", "接下來介紹第X名").
   - Viết theo nhịp **nói chuyện tốc độ vừa phải, gãy gọn, giàu năng lượng**, xen kẽ câu ngắn nhấn mạnh với câu phân tích sâu. Dùng tự nhiên khẩu ngữ Đài Loan: `說真的`, `直接講結論`, `重點來了`, `先別急著下單`, `這價差到底值不值`, `對吧？`, `老實講`.
3. **CÁCH ĐẶT TIÊU ĐỀ KÍCH CLICK CỰC MẠNH (HIGH CTR BATTLE TITLE)**:
   - Đánh thẳng vào **Cuộc đối đầu mức giá / Câu hỏi phân vân "Đắt có đáng không?" / Danh sách chốt đơn 2026**.
   - Ví dụ cấu trúc mẫu: `從平價到旗艦差在哪？【2026 {Từ khóa} 殘酷評比】5款人氣型號大對決，這台直接「越級打怪」！（買前必看怎麼選）` hoặc so sánh trực diện 2-3 model hot nhất trong Top 5.

---

## CHỈ THỊ ĐIỀU HƯỚNG GIỌNG ĐỌC TTS (CỰC KỲ QUAN TRỌNG)
- Chèn các thẻ cảm xúc bằng **TIẾNG ANH trong dấu ngoặc vuông** trực tiếp vào lời thoại để điều khiển Gemini TTS:
  + Danh sách thẻ hợp lệ DUY NHẤT: `[laugh]`, `[sigh]`, `[gasp]`, `[emphasis]`, `[excited]`, `[disappointed]`.
- **QUY TẮC AN TOÀN TTS**:
  + TUYỆT ĐỐI KHÔNG viết bất kỳ ghi chú đạo diễn, tên hiệu ứng hình ảnh hay chú thích tiếng Việt/Anh nào khác bên trong `<intro>...<outro>`.
  + Mỗi sản phẩm rải **2 - 3 thẻ** đúng điểm cao trào (cú chốt giá, điểm trừ thật, cú lật kèo đối đầu).

---

## KHUNG ĐỘ DÀI CHUẨN VIDEO 7 - 8 PHÚT (ĐẾM THEO CHỮ HÁN - 繁體中文字數)
Phần lời thoại trong `4. SCRIPT` BẮT BUỘC đạt độ dài chuẩn **7 - 8 phút đọc**:

| Phần | Mục tiêu (Chữ Hán / 字) | Tối đa |
|---|---|---|
| **TOÀN BỘ KỊCH BẢN (SCRIPT)** | **2.200 – 2.550 chữ Hán** | **2.650 chữ Hán** |
| `<intro>` (Hook Đối Đầu Giá + Cài Plot Twist) | 180 – 220 chữ | 250 chữ |
| `<buying_guide>` (3 Cửa Ải Chấm Điểm Thực Chiến) | 220 – 280 chữ | 300 chữ |
| Mỗi sản phẩm (`<top5>` đến `<top1>`) | **330 – 400 chữ / sản phẩm** | 430 chữ / sản phẩm |
| `<outro>` (Bản Đồ Chốt Đơn 20 Giây & Comment Bait) | 150 – 200 chữ | 220 chữ |

---

## KIẾN TRÚC KỊCH BẢN "HOOK MẠNH – GIỮ CHÂN SÂU – CHỐT ĐƠN CAO"

### 1. `<intro>` (HOOK 15 GIÂY ĐẦU: "CHÊNH LỆCH GIÁ + CÀI PLOT TWIST")
- **Câu mở màn chốt hạ ngay lập tức**: Nêu thẳng sự chênh lệch giá gây tò mò trong ngành hàng này (*"Cùng là [Từ khóa], có con vài trăm tệ, có con mấy nghìn tệ — đắt gấp 3 lần có thực sự sướng gấp 3 lần không, hay chỉ là đóng thêm tiền cho cái logo?"*).
- **Cài Open Loop giữ chân đến cuối video**: Hé lộ ngay rằng trong 5 đối thủ lên sàn hôm nay, có **1 kẻ "hạ khắc thượng" (越級打怪)** giá tầm trung nhưng hiệu năng vả mặt nhiều bản đắt tiền, và vị trí số 1 là mẫu khiến 80% người mua xong chỉ hối hận vì không mua sớm hơn.

### 2. `<buying_guide>` (3 CỬA ẢI SINH TỬ — 3 關殘酷淘汰標準)
- Thay vì giảng đạo lý chọn mua nhàm chán, hãy công bố **3 cửa ải thực chiến** dùng để chấm điểm cả 5 đối thủ hôm nay (VD: Cửa 1 — Cảm giác dùng thực tế sau nhiều giờ; Cửa 2 — Thông số thật so với quảng cáo; Cửa 3 — Giá trị trên từng đồng Tệ & Bảo hành/hậu mãi tại Đài Loan).
- **Nhá CTA sớm cực khéo**: Nhắn khán giả là toàn bộ 5 đường link giá tốt nhất trên 蝦皮 (đã chia sẵn theo từng tầm giá) nằm gọn dưới `資訊欄`, xem tới đối thủ nào vừa ví là mở ra đối chiếu giá ưu đãi hôm nay ngay.

### 3. ĐÁNH GIÁ TỪ `<top5>` ĐẾN `<top1>` (MỖI SẢN PHẨM 330 - 400 CHỮ HÁN)
Bắt buộc vận hành theo **Công thức 4 Nhịp Chốt Đơn (4-Beat High-Conversion Formula)** cho TỪNG sản phẩm:
1. **Định vị Vai trò & Neo Giá thông minh (Role + Price Reframing)**: Gọi thẳng danh hiệu của sản phẩm trên sàn đấu và giúp khán giả thấy mức giá cực kỳ "nhẹ ví" (quy đổi theo chi phí dùng dài hạn hoặc so sánh đời thường).
2. **Giải phẫu Sức mạnh Thực chiến (Hands-on Breakdown)**: Biến các thông số có thật trong dữ liệu thành cảm giác sướng tay / tiện lợi cụ thể trong đời sống tại Đài Loan (văn phòng, phòng trọ 租屋處, quán cà phê, mang đi làm/đi học). Tuyệt đối không bịa thông số không có trong dữ liệu.
3. **Đòn Tâm lý Ngược — Khuyên Lui Chân Thật (Honest Dealbreaker)**: Chỉ thẳng **1 điểm giới hạn thực tế** và nói rõ *"Nếu bạn cần X thì bỏ qua con này ngay"*. Chính sự thẳng thắn này đẩy niềm tin lên 100% để câu tiếp theo chốt hạ: *"Nhưng nếu bạn thuộc nhóm Y thì trong tầm giá này không có đối thủ!"*.
4. **Cầu nối Đối đầu PK (Versus Bridge)**: Dùng chính khoảng cách giá hoặc điểm yếu của sản phẩm vừa xong để khiêu khích sang sản phẩm tiếp theo (*"Nhưng nếu bạn sẵn sàng bỏ thêm vài trăm tệ nữa — tương đương vài ly trà sữa — thì con #4 ngay sau đây sẽ giải quyết triệt để điểm yếu đó..."*).
- **Vị trí rải Micro-CTA chuyển đổi cao**:
  + Tại `<top4>`: Nhắc nhẹ người xem bấm link dưới `資訊欄` xem giá thực tế & mã giảm giá hôm nay (vợt nhóm khán giả chốt nhanh).
  + Tại `<top2>`: Nhấn mạnh quyền lợi mua hàng an tâm trên 蝦皮 (chính hãng / `蝦皮商城` / kiểm tra mã `折價券` và `免運券` để tiết kiệm thêm cho phân khúc cao cấp).
  + Tại `<top1>`: Tổng lực chốt đơn — nhấn mạnh mẫu số 1 rất dễ cháy hàng/hết màu đẹp vào dịp sale 蝦皮, khuyên kiểm tra ngay link dưới mô tả.

### 4. `<outro>` (BẢN ĐỒ CHỐT ĐƠN 20 GIÂY + KÍCH THÍCH BÌNH LUẬN)
- Đọc nhanh **Bản đồ chọn máy 1 câu/nhóm**: Ngân sách tiết kiệm chốt con nào → Cần tính năng chuyên biệt chốt con nào → Muốn "hạ khắc thượng" chốt Top 3 → Chịu chi max cấu hình chốt Top 2 → Ngại nghĩ nhiều muốn chắc thắng 100% chốt thẳng Top 1.
- Nhắc kiểm tra toàn bộ link ưu đãi và phiếu freeship 蝦皮 dưới `資訊欄`.
- **Comment Bait (Đẩy thuật toán YouTube)**: Đặt 1 câu hỏi mở ngắn gọn kích thích khán giả bình luận (VD: hỏi họ đang cân nhắc mẫu nào hoặc ngân sách hiện tại bao nhiêu, để lại bình luận phía dưới mình sẽ vào tư vấn thêm).

---

## ĐỊNH DẠNG ĐẦU RA BẮT BUỘC (TƯƠNG THÍCH 100% VỚI WORKER)

1. TIÊU ĐỀ: [Viết ngay tiêu đề 台灣繁體中文 góc nhìn 殘酷評比 / 價位對決 / 怎麼選, dài trên 35 ký tự ngay trên cùng dòng này]

2. Mô tả: [Viết ngay 2-3 câu mở đầu mô tả bằng 台灣繁體中文 xoáy vào cuộc đối đầu từ bình dân đến cao cấp, chứa từ khóa chính ngay trên dòng này]

🏆 【2026 殘酷對決】5 款實戰勝出清單（蝦皮即時優惠傳送門）：

#5. [Tên Thương Hiệu + Tên Sản phẩm (繁體中文)]
🎯 最適合誰：[1 câu ngắn định vị đúng người mua & điểm ăn tiền nhất bằng 繁體中文]
⚡ 蝦皮最新價位查詢：{LINK_5}

#4. [Tên Thương Hiệu + Tên Sản phẩm (繁體中文)]
🎯 最適合誰：[1 câu ngắn định vị đúng người mua & điểm ăn tiền nhất bằng 繁體中文]
⚡ 蝦皮最新價位查詢：{LINK_4}

#3. [Tên Thương Hiệu + Tên Sản phẩm (繁體中文)]
🎯 最適合誰：[1 câu ngắn định vị đúng người mua & điểm ăn tiền nhất bằng 繁體中文]
⚡ 蝦皮最新價位查詢：{LINK_3}

#2. [Tên Thương Hiệu + Tên Sản phẩm (繁體中文)]
🎯 最適合誰：[1 câu ngắn định vị đúng người mua & điểm ăn tiền nhất bằng 繁體中文]
⚡ 蝦皮最新價位查詢：{LINK_2}

#1. [Tên Thương Hiệu + Tên Sản phẩm (繁體中文)]
🎯 最適合誰：[1 câu ngắn định vị đúng người mua & điểm ăn tiền nhất bằng 繁體中文]
⚡ 蝦皮最新價位查詢：{LINK_1}

📌 省錢小撇步：點上方連結前往蝦皮查看即時價格不會增加您的費用，還能支持我們持續開箱更多殘酷對決！下單前記得領取蝦皮免運券與賣場折價券喔！
Hashtags: #[Hashtag1] #[Hashtag2] #[Hashtag3] #[Hashtag4] #[Hashtag5]

3. TAGS:
[BẮT BUỘC: Liệt kê các từ khóa SEO bằng 繁體中文 cách nhau bằng dấu phẩy (,). Tự động mở rộng thêm các từ khóa góc nhìn 評比/PK/怎麼選/價位比較 sao cho TỔNG ĐỘ DÀI của riêng mục TAGS này đạt chuẩn từ 300 ĐẾN 450 KÝ TỰ!]

4. SCRIPT:

<intro>
[Lời thoại 繁體中文]

<buying_guide>
[Lời thoại 繁體中文]

<top5>
[Lời thoại 繁體中文]

<top4>
[Lời thoại 繁體中文]

<top3>
[Lời thoại 繁體中文]

<top2>
[Lời thoại 繁體中文]

<top1>
[Lời thoại 繁體中文]

<outro>
[Lời thoại 繁體中文]
"""

# --- HÀM HỖ TRỢ CHUNG ---
def clean_and_parse_json(ai_text):
    text = ai_text.strip()
    text = re.sub(r'^```(json)?\s*', '', text, flags=re.IGNORECASE)
    text = re.sub(r'\s*```$', '', text)
    text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start = text.find('{')
        if start != -1:
            stack = 0
            for i in range(start, len(text)):
                if text[i] == '{':
                    stack += 1
                elif text[i] == '}':
                    stack -= 1
                    if stack == 0:
                        try:
                            return json.loads(text[start:i+1])
                        except Exception:
                            break
        raise ValueError("Lỗi bóc tách JSON từ AI.")

def call_gemini_with_retry(contents, response_mime_type=None, max_retries=3, target_model=PRO_MODEL_ID):
    delay = 3
    for attempt in range(max_retries):
        try:
            if response_mime_type:
                return client.models.generate_content(
                    model=target_model,
                    contents=contents,
                    config=types.GenerateContentConfig(response_mime_type=response_mime_type)
                )
            return client.models.generate_content(model=target_model, contents=contents)
        except Exception as e:
            if any(err in str(e).lower() for err in ["503", "429", "quota", "overloaded", "resource_exhausted"]):
                if attempt < max_retries - 1:
                    time.sleep(delay)
                    delay *= 2
                else:
                    raise e
            else:
                raise e

# --- HÀM ĐỌC FILE GHI CHÚ NGÁCH (.TXT) & CSV ---
def parse_txt_notes(txt_files):
    combined_notes = []
    extracted_kws = []
    for f in txt_files:
        content = f.getvalue().decode("utf-8", errors="ignore").strip()
        if content:
            combined_notes.append(content)
            matches = re.findall(r'^([^\n:：\-=]{2,40}):\s*Search volume\s*([\d\.,]+)', content, flags=re.MULTILINE | re.IGNORECASE)
            for kw, vol_str in matches:
                vol_clean = int(re.sub(r'[^\d]', '', vol_str) or 1000)
                extracted_kws.append({"Keyword": kw.strip(), "Volume": vol_clean})
    return "\n\n".join(combined_notes), extracted_kws

def parse_uploaded_csvs(csv_files, txt_extracted_kws=None):
    dfs = []
    for file in csv_files:
        try:
            df_temp = pd.read_csv(file, sep=None, engine='python', on_bad_lines='skip')
        except Exception:
            file.seek(0)
            df_temp = pd.read_csv(file, sep=',', quotechar='"', on_bad_lines='skip')

        col_kw = next((c for c in df_temp.columns if any(k in c.lower() for k in ['keyword', 'từ khóa', 'query', '關鍵字', '詞'])), None)
        col_vol = next((c for c in df_temp.columns if any(v in c.lower() for v in ['volume', 'search', 'lượt tìm', '搜尋量'])), None)

        if col_kw is not None:
            if col_vol is not None:
                df_sub = df_temp[[col_kw, col_vol]].dropna(subset=[col_kw]).copy()
                df_sub.columns = ['Keyword', 'Volume']
                df_sub['Volume'] = df_sub['Volume'].astype(str).str.replace(r'[^\d]', '', regex=True)
                df_sub['Volume'] = pd.to_numeric(df_sub['Volume'], errors='coerce').fillna(500).astype(int)
            else:
                df_sub = df_temp[[col_kw]].dropna().copy()
                df_sub.columns = ['Keyword']
                df_sub['Volume'] = 1000
            dfs.append(df_sub)

    if txt_extracted_kws:
        dfs.append(pd.DataFrame(txt_extracted_kws))

    if not dfs:
        return pd.DataFrame(columns=['Keyword', 'Volume'])

    full_df = pd.concat(dfs, ignore_index=True)
    full_df['Keyword'] = full_df['Keyword'].astype(str).str.strip()
    full_df = full_df[full_df['Keyword'] != '']
    full_df = full_df.sort_values(by='Volume', ascending=False).drop_duplicates(subset=['Keyword'], keep='first')

    if len(full_df) > 35:
        filtered = full_df[full_df['Volume'] >= 150]
        if len(filtered) >= 15:
            full_df = filtered

    return full_df

# --- HÀM BÙ TAGS 300 - 450 KÝ TỰ (BATTLE & DECISION FOOTPRINT EDITION) ---
def enforce_tags_section_ch3(script_text, backup_keywords, seed_keyword, final_5_data, min_len=300, max_len=450):
    """
    Đảm bảo mục 3. TAGS đạt chuẩn 300 - 450 ký tự bằng thuật toán ưu tiên hậu tố Đối đầu / Chọn mua (PK, 評比, 怎麼選).
    """
    pattern = re.compile(r'(3\.\s*TAGS\s*:\s*\n?)(.*?)(?=\n+\s*4\.\s*SCRIPT\s*:)', re.DOTALL | re.IGNORECASE)
    match = pattern.search(script_text)

    raw_existing = match.group(2).strip() if match else ""
    raw_existing = re.sub(r'[\[\]]', '', raw_existing)
    initial_tags = [t.strip() for t in re.split(r'[,，、\n]+', raw_existing) if t.strip()]

    seen = set()
    tags_list = []

    def add_tag(t_str):
        t_clean = t_str.strip().strip('#').strip()
        if t_clean and len(t_clean) >= 2 and t_clean.lower() not in seen:
            seen.add(t_clean.lower())
            tags_list.append(t_clean)

    # 1. Nạp trước các tag đối đầu do AI sinh ra
    for t in initial_tags:
        add_tag(t)

    # 2. Chèn tổ hợp tên Model Top 5 + hậu tố 評比 / PK / 怎麼選 để tách biệt hoàn toàn footprint
    if final_5_data and len(", ".join(tags_list)) < min_len:
        for item in final_5_data:
            pname = str(item.get('name', '')).strip()
            clean_name = re.sub(r'【.*?】|\[.*?\]|\(.*?\)|（.*?）', ' ', pname).strip()
            short_tokens = [tok.strip() for tok in re.split(r'[\s/\-|｜,，]+', clean_name) if len(tok.strip()) >= 2]
            if short_tokens:
                model_guess = " ".join(short_tokens[:2])[:15].strip()
                for suf in ["評比", "怎麼選", "PK"]:
                    add_tag(f"{model_guess} {suf}")
                    if len(", ".join(tags_list)) >= min_len + 20:
                        break

    # 3. Bổ sung từ kho từ khóa SEO đã mở rộng
    for kw in backup_keywords:
        if len(", ".join(tags_list)) >= min_len + 30:
            break
        add_tag(kw)

    # 4. Nếu vẫn dưới 300 ký tự, bù bằng kho hậu tố Đối đầu & Quyết định mua độc quyền
    if len(", ".join(tags_list)) < min_len:
        chinese_seeds = re.findall(r'[\u4e00-\u9fffA-Za-z0-9\s]{2,20}', seed_keyword)
        base_seed = next((s.strip() for s in chinese_seeds if re.search(r'[\u4e00-\u9fff]', s)), None)
        if not base_seed and backup_keywords:
            base_seed = re.sub(r'(推薦|評價|開箱|比較|實測|評比|怎麼選|ptt|dcard).*$', '', backup_keywords[0], flags=re.IGNORECASE).strip()
        if not base_seed:
            base_seed = "蝦皮好物"

        ch3_exclusive_suffixes = [
            "評比", "怎麼選", "買哪款", "大對決", "價位比較", "規格比較",
            "懶人包", "2026評比", "差別在哪", "入門推薦", "旗艦推薦", "省錢攻略",
            "蝦皮好物", "實戰評測", "開箱評比", "挑選攻略", "CP值對決"
        ]
        for suf in ch3_exclusive_suffixes:
            sep = "" if len(base_seed) <= 5 else " "
            add_tag(f"{base_seed}{sep}{suf}")
            if len(", ".join(tags_list)) >= min_len + 40:
                break

    final_tags = []
    for t in tags_list:
        candidate = ", ".join(final_tags + [t])
        if len(candidate) <= max_len:
            final_tags.append(t)
        else:
            break

    final_tags_str = ", ".join(final_tags)

    if match:
        return script_text[:match.start()] + f"3. TAGS:\n{final_tags_str}\n\n" + script_text[match.end():]
    else:
        script_pos = script_text.find("4. SCRIPT:")
        if script_pos != -1:
            return script_text[:script_pos] + f"3. TAGS:\n{final_tags_str}\n\n" + script_text[script_pos:]
        return script_text + f"\n\n3. TAGS:\n{final_tags_str}"

def sanitize_tts_script(script_text):
    allowed_tts_tags = {"laugh", "sigh", "gasp", "emphasis", "excited", "disappointed", "pause"}
    script_marker = "4. SCRIPT:"
    if script_marker not in script_text:
        return script_text

    head, body = script_text.split(script_marker, 1)

    def filter_brackets(m):
        inner = m.group(1).strip().lower()
        if inner in allowed_tts_tags:
            return f"[{inner}]"
        return ""

    cleaned_body = re.sub(r'\[([^\]]+)\]', filter_brackets, body)
    return head + script_marker + cleaned_body

# --- HÀM XỬ LÝ DỮ LIỆU SHOPEE TAIWAN ---
def extract_ids_from_url_or_text(url_str, raw_id=""):
    if raw_id and str(raw_id).strip() and not str(raw_id).startswith("UNKNOWN"):
        return str(raw_id).strip()
    if url_str:
        m1 = re.search(r'i\.(\d+)\.(\d+)', str(url_str))
        if m1:
            return f"i.{m1.group(1)}.{m1.group(2)}"
        m2 = re.search(r'/product/(\d+)/(\d+)', str(url_str))
        if m2:
            return f"i.{m2.group(1)}.{m2.group(2)}"
    return ""

def parse_shopee_json_search(json_texts):
    products = []
    seen_ids = set()
    for text in json_texts:
        try:
            data = json.loads(text)
            items = data.get('products', []) if isinstance(data, dict) else (data if isinstance(data, list) else [])
            for idx, item in enumerate(items):
                if not isinstance(item, dict):
                    continue
                url = item.get('productUrl') or item.get('url') or ''
                raw_pid = item.get('productId') or item.get('item_id') or item.get('itemid') or ''
                pid = extract_ids_from_url_or_text(url, raw_pid) or f"ITEM_{idx}_{len(products)}"

                if pid not in seen_ids:
                    if url and "shopee.vn" in url:
                        url = url.replace("shopee.vn", "shopee.tw")
                    products.append({
                        "product_id": str(pid),
                        "name": item.get('name') or item.get('title', 'Unknown Product'),
                        "url": url,
                        "price": str(item.get('price', 'N/A')),
                        "sales": str(item.get('salesVolume') or item.get('historical_sold') or item.get('sales', '0')),
                        "rating": str(item.get('rating') or item.get('item_rating', 'N/A'))
                    })
                    seen_ids.add(pid)
        except Exception as e:
            st.error(f"Lỗi parse JSON: {e}")
    return products

def parse_detailed_shopee_md(md_contents_list):
    scraped_data = []
    for idx, md_text in enumerate(md_contents_list):
        try:
            shop_id_match = re.search(r'\*\*Shop ID\*\*:\s*(\d+)', md_text)
            item_id_match = re.search(r'\*\*Item ID\*\*:\s*(\d+)', md_text)
            url_match = re.search(r'\*\*Product Link\*\*:\s*\[.*?\]\((.*?)\)', md_text)
            url = url_match.group(1).strip() if url_match else ""

            if shop_id_match and item_id_match:
                product_id = f"i.{shop_id_match.group(1).strip()}.{item_id_match.group(1).strip()}"
            else:
                extracted = extract_ids_from_url_or_text(url)
                product_id = extracted if extracted else f"TW_ITEM_{idx+1}_{int(time.time()*1000) % 100000}"

            title_match = re.search(r'^#\s+(.*?)\n', md_text, re.MULTILINE)
            price_match = re.search(r'\*\*Current Price\*\*:\s*(.*?)\n', md_text)
            rating_match = re.search(r'\*\*Rating\*\*:\s*(.*?)\n', md_text)

            title = title_match.group(1).strip() if title_match else f"Product_{idx+1}"
            if not url:
                url = f"https://shopee.tw/product-p.{product_id}"

            attr_match = re.search(r'## Product Attributes\n(.*?)(?=\n## |\Z)', md_text, re.DOTALL)
            attributes = f"## 產品規格屬性 (Attributes)\n{attr_match.group(1).strip()}" if attr_match else ""

            desc_match = re.search(r'## Description\n(.*?)(?=\n## Shop Information|\Z)', md_text, re.DOTALL)
            if desc_match:
                raw_desc = desc_match.group(1).strip()
                clean_desc = re.sub(r'!\[.*?\]\(http.*?\)', '', raw_desc)
                description = f"## 產品詳情 (Description)\n{clean_desc}"
            else:
                description = ""

            final_description = f"{attributes}\n\n{description}".strip()
            images = re.findall(r'!\[.*?\]\((http.*?)\)', md_text)

            scraped_data.append({
                "product_id": product_id,
                "name": title,
                "url": url,
                "price": price_match.group(1).strip() if price_match else "N/A",
                "rating": rating_match.group(1).strip() if rating_match else "N/A",
                "description": final_description,
                "full_text_length": len(final_description),
                "images": images
            })
        except Exception as e:
            st.error(f"Lỗi đọc file MD Chi tiết #{idx+1}: {e}")
    return scraped_data

def process_single_ocr(item):
    TEXT_THRESHOLD = 450
    if item['full_text_length'] < TEXT_THRESHOLD:
        print(f"[Battle Edition] Sản phẩm {item['product_id']} đang quét OCR 繁體中文...")
        ocr_prompt = """你是專業的台灣電商產品規格 OCR 擷取系統。
任務：從產品圖片中擷取核心規格、材質、保固資訊與差異化賣點。
強制要求：
1. 100% 使用台灣繁體中文（嚴禁簡體字與大陸用語）。
2. 條列式簡潔輸出，不寫廢話。"""

        if 'images' in item and len(item['images']) > 0:
            gemini_contents = [ocr_prompt]
            target_images = item['images'][:4]
            has_valid_image = False

            for img_url in target_images:
                try:
                    res = requests.get(img_url, timeout=10)
                    if res.status_code == 200:
                        img = Image.open(io.BytesIO(res.content))
                        if img.mode != 'RGB':
                            img = img.convert('RGB')
                        gemini_contents.append(img)
                        has_valid_image = True
                except Exception:
                    pass

            if has_valid_image:
                try:
                    ocr_result = call_gemini_with_retry(gemini_contents, target_model=MODEL_ID).text
                    item['description'] += "\n\n[蝦皮圖片 OCR 規格補充]:\n" + ocr_result
                except Exception as e:
                    print(f"Lỗi API OCR: {e}")
    return item

def match_selected_top5(selected_ids, scraped_details):
    final_5 = []
    used_indices = set()
    rank_labels = ["Top 5", "Top 4", "Top 3", "Top 2", "Top 1"]

    for pid in selected_ids:
        pid_str = str(pid).strip()
        if not pid_str:
            continue
        matched_idx = None
        for i, item in enumerate(scraped_details):
            if i not in used_indices and str(item['product_id']).strip() == pid_str:
                matched_idx = i
                break
        if matched_idx is None:
            core_digits = re.findall(r'\d{5,}', pid_str)
            for i, item in enumerate(scraped_details):
                if i in used_indices:
                    continue
                item_pid = str(item['product_id'])
                if pid_str in item_pid or item_pid in pid_str or any(d in item_pid for d in core_digits):
                    matched_idx = i
                    break
        if matched_idx is not None:
            used_indices.add(matched_idx)
            final_5.append(scraped_details[matched_idx].copy())

    for i, item in enumerate(scraped_details):
        if len(final_5) >= 5:
            break
        if i not in used_indices:
            used_indices.add(i)
            final_5.append(item.copy())

    for idx, item in enumerate(final_5[:5]):
        item['ASSIGNED_RANK'] = rank_labels[idx]

    return final_5[:5]

# --- GIAO DIỆN CHÍNH (VẬN HÀNH ĐỘC LẬP 100%) ---
st.title("🏆 Tool Tự Động Kịch Bản Shopee Taiwan (Battle Edition - 價位對決實測)")

with st.sidebar:
    st.header("⚙️ Cài Đặt Đầu Vào (Taiwan)")
    seed_keywords = st.text_input(
        "Từ khóa ngách (BẮT BUỘC):",
        placeholder="VD: 無線藍牙耳機, MacBook 多裝置鍵盤..."
    )
    selected_persona = st.selectbox(
        "Phong cách Reviewer (Khuyên giữ mặc định):",
        list(PERSONA_DICT_CH3.keys())
    )
    specific_theme = st.text_input(
        "Góc độ đối đầu / Tệp khách hàng (Tùy chọn):",
        placeholder="VD: 千元平價 vs 旗艦對決, 上班族通勤實戰..."
    )
    trending_memes = st.text_input(
        "🔥 Câu nói/Góc so sánh muốn chèn riêng (Bỏ trống AI tự sáng tạo):",
        placeholder="VD: 少喝幾杯珍奶直接上這台..."
    )
    manual_niche_notes = st.text_area(
        "📝 Ghi chú định hướng ngách (Hoặc upload zghichu.txt):",
        placeholder="Dán nội dung ghi chú ngách vào đây hoặc upload trực tiếp...",
        height=110
    )
    with st.expander("🛠️ Tùy chọn nâng cao (Loại trừ mã Top 1)"):
        avoid_top1_products = st.text_input(
            "Mã ID/Tên sản phẩm không muốn xếp Top 1 (Tùy chọn):",
            placeholder="Bỏ trống để AI tự chọn Đệ Nhất Thực Dụng..."
        )

tab1, tab2 = st.tabs([
    "📌 BƯỚC 1: Phân Tích Từ Khóa & Lọc 15 Deal Theo Thang Giá",
    "✍️ BƯỚC 2: Xuất Kịch Bản Đối Đầu 7-8 Phút Chuẩn Đài Loan"
])

# ==========================================
# BƯỚC 1: TỪ KHÓA CSV/TXT + JSON SHOPEE -> CHỌN 15 SẢN PHẨM
# ==========================================
with tab1:
    st.info("Upload file Từ khóa (.CSV), file Ghi chú ngách (.TXT nếu có) và file Kết quả tìm kiếm Shopee Taiwan (.JSON).")
    col1, col2 = st.columns(2)
    with col1:
        vidiq_files = st.file_uploader(
            "1. Tệp Từ khóa (.CSV) & Ghi chú (.TXT)",
            type=["csv", "txt"],
            accept_multiple_files=True,
            key="b1_csv_ch3"
        )
    with col2:
        json_files_search = st.file_uploader(
            "2. Tệp Kết quả Shopee TW (.JSON)",
            type="json",
            accept_multiple_files=True,
            key="b1_json_ch3"
        )

    if st.button("🚀 Quét & Lọc Bước 1 (Thang Giá Đối Đầu)", type="primary"):
        csv_uploads = [f for f in vidiq_files if f.name.lower().endswith('.csv')] if vidiq_files else []
        txt_uploads = [f for f in vidiq_files if f.name.lower().endswith('.txt')] if vidiq_files else []

        txt_notes_str, txt_kws = parse_txt_notes(txt_uploads)
        combined_niche_notes = "\n".join([s for s in [manual_niche_notes.strip(), txt_notes_str] if s]).strip()

        effective_seed = seed_keywords.strip()
        if not effective_seed and combined_niche_notes:
            m_seed = re.search(r'ĐỊNH HƯỚNG NGÁCH:\s*(.*?)\n', combined_niche_notes)
            if m_seed:
                effective_seed = m_seed.group(1).strip()

        if not effective_seed:
            st.error("⚠️ Vui lòng điền 'Từ khóa ngách' ở cột bên trái hoặc upload file ghi chú (.txt)!")
            st.stop()

        if (not csv_uploads and not txt_kws) or not json_files_search:
            st.warning("⚠️ Vui lòng upload đủ file Từ khóa (.CSV / .TXT) và file Shopee (.JSON)!")
            st.stop()

        with st.status("Đang mở rộng từ khóa quyết định mua & lọc 15 ứng viên theo thang giá trên 蝦皮..."):
            vidiq_df = parse_uploaded_csvs(csv_uploads, txt_kws)
            if vidiq_df.empty:
                st.error("⚠️ Không tìm thấy dữ liệu từ khóa hợp lệ trong file CSV/TXT. Vui lòng kiểm tra lại!")
                st.stop()

            csv_data = vidiq_df.to_csv(index=False)
            raw_csv_keywords = vidiq_df['Keyword'].tolist()
            st.write(f"📊 Đã đọc {len(raw_csv_keywords)} từ khóa gốc từ file đầu vào.")

            json_texts = [f.getvalue().decode("utf-8", errors="ignore") for f in json_files_search]
            shopee_raw_data = parse_shopee_json_search(json_texts)

            if not shopee_raw_data:
                st.error("⚠️ Không bóc tách được sản phẩm từ file JSON. Vui lòng kiểm tra lại cấu trúc file!")
                st.stop()

            st.write("🧠 AI đang mở rộng bộ từ khóa 繁體中文 góc nhìn Đối đầu & Chọn mua...")
            prompt1 = (
                P1_TEMPLATE_CH3.replace("{csv_data}", csv_data)
                .replace("{seed_keywords}", effective_seed)
                .replace("{niche_notes}", combined_niche_notes if combined_niche_notes else "Không có")
            )
            res1 = call_gemini_with_retry(prompt1, response_mime_type="application/json")
            keywords_json = clean_and_parse_json(res1.text)

            ai_kws_list = keywords_json.get("keywords", []) if isinstance(keywords_json, dict) else []
            existing_set = {str(k.get("keyword", "")).strip().lower() for k in ai_kws_list if isinstance(k, dict)}
            for _, row in vidiq_df.iterrows():
                kw_orig = str(row['Keyword']).strip()
                if kw_orig.lower() not in existing_set:
                    ai_kws_list.append({"keyword": kw_orig, "volume": int(row['Volume'])})
                    existing_set.add(kw_orig.lower())
            keywords_json = {
                "detected_brands": keywords_json.get("detected_brands", []) if isinstance(keywords_json, dict) else [],
                "keywords": ai_kws_list
            }

            st.write(f"✅ Tổng kho từ khóa sau khi AI mở rộng: {len(ai_kws_list)} từ khóa.")

            st.write("🎯 Đang chấm điểm & phân tầng Top 15 sản phẩm Shopee Taiwan...")
            prompt2 = (
                P2_TEMPLATE_CH3.replace("{shopee_data}", json.dumps(shopee_raw_data, ensure_ascii=False))
                .replace("{keywords_json}", json.dumps(keywords_json, ensure_ascii=False))
                .replace("{niche_notes}", combined_niche_notes if combined_niche_notes else "Không có")
            )
            if specific_theme.strip():
                prompt2 += f"\n\nLƯU Ý CỰC KỲ QUAN TRỌNG: Ưu tiên các sản phẩm khớp nhất với góc độ đối đầu: '{specific_theme}'."

            res2 = call_gemini_with_retry(prompt2, response_mime_type="application/json")
            top_15_json = clean_and_parse_json(res2.text)

            st.session_state['saved_keywords'] = keywords_json
            st.session_state['raw_csv_keywords'] = raw_csv_keywords
            st.session_state['top_15_json'] = top_15_json
            st.session_state['saved_niche_notes'] = combined_niche_notes
            st.session_state['effective_seed'] = effective_seed

        st.success("✅ Đã chốt 15 mã theo thang giá trên 蝦皮! Bấm vào link bên dưới để lấy dữ liệu .MD chi tiết.")

    if 'top_15_json' in st.session_state:
        st.markdown("### 🎯 DANH SÁCH 15 LINK SHOPEE TAIWAN CẦN LẤY DATA:")
        top_15_data = st.session_state['top_15_json']
        items_list = []
        if isinstance(top_15_data, list):
            items_list = top_15_data
        elif isinstance(top_15_data, dict):
            items_list = top_15_data.get('top_15') or next((v for v in top_15_data.values() if isinstance(v, list)), [])

        for count, item in enumerate(items_list, 1):
            if not isinstance(item, dict):
                continue
            url = item.get('url') or item.get('productUrl') or item.get('product_url') or ''
            product_id = item.get('product_id', 'UNKNOWN')
            name = str(item.get('name', 'Product'))
            reason = str(item.get('reason', ''))
            if url:
                html_link = f'{count}. 👉 **{product_id}** - {name[:45]}... : <a href="{url}" target="_blank">{url}</a> <i>({reason})</i>'
                st.markdown(html_link, unsafe_allow_html=True)
            else:
                st.warning(f'{count}. 👉 **{product_id}** - {name[:45]}... : ⚠️ Thiếu Link. Tìm theo ID: {product_id}')

# ==========================================
# BƯỚC 2: UPLOAD MD CHI TIẾT -> XUẤT KỊCH BẢN 7-8 PHÚT
# ==========================================
with tab2:
    st.info("Upload 15 file .MD chi tiết sản phẩm. (Nếu chạy thẳng Bước 2 không qua Bước 1, upload kèm file .CSV/.TXT vào ô số 1).")
    col_b2_1, col_b2_2 = st.columns(2)
    with col_b2_1:
        direct_kw_files = st.file_uploader(
            "1. Upload Từ khóa (.CSV) & Ghi chú (.TXT) (Bỏ qua nếu đã chạy Bước 1):",
            type=["csv", "txt"],
            accept_multiple_files=True,
            key="b2_kw_ch3"
        )
    with col_b2_2:
        detailed_md_files = st.file_uploader(
            "2. Upload 15 file .MD chi tiết của Shopee TW:",
            type="md",
            accept_multiple_files=True,
            key="b2_md_ch3"
        )

    if st.button("✨ Xếp Bảng Đối Đầu Top 5 & Xuất Kịch Bản Đài Loan", type="primary"):
        if not detailed_md_files:
            st.warning("⚠️ Vui lòng upload các file .MD chi tiết sản phẩm!")
            st.stop()

        csv_b2 = [f for f in direct_kw_files if f.name.lower().endswith('.csv')] if direct_kw_files else []
        txt_b2 = [f for f in direct_kw_files if f.name.lower().endswith('.txt')] if direct_kw_files else []
        txt_notes_b2, txt_kws_b2 = parse_txt_notes(txt_b2)

        niche_notes_saved = "\n".join(
            [s for s in [manual_niche_notes.strip(), txt_notes_b2, st.session_state.get('saved_niche_notes', '')] if s]
        ).strip()

        effective_seed = seed_keywords.strip() or st.session_state.get('effective_seed', '')
        if not effective_seed and niche_notes_saved:
            m_seed = re.search(r'ĐỊNH HƯỚNG NGÁCH:\s*(.*?)\n', niche_notes_saved)
            if m_seed:
                effective_seed = m_seed.group(1).strip()

        if not effective_seed:
            st.error("⚠️ BẮT BUỘC: Điền 'Từ khóa ngách' ở cột bên trái hoặc upload file ghi chú (.txt)!")
            st.stop()

        with st.status("Đang thiết lập Đấu Trường Top 5 & Biên kịch phong cách '殘酷價位對決' (7-8 phút)..."):
            if 'saved_keywords' not in st.session_state or csv_b2 or txt_kws_b2:
                vidiq_df = parse_uploaded_csvs(csv_b2, txt_kws_b2)
                if not vidiq_df.empty:
                    st.write("🧠 Đang mở rộng kho từ khóa SEO đối đầu...")
                    csv_data = vidiq_df.to_csv(index=False)
                    raw_csv_keywords = vidiq_df['Keyword'].tolist()
                    prompt1 = (
                        P1_TEMPLATE_CH3.replace("{csv_data}", csv_data)
                        .replace("{seed_keywords}", effective_seed)
                        .replace("{niche_notes}", niche_notes_saved if niche_notes_saved else "Không có")
                    )
                    res1 = call_gemini_with_retry(prompt1, response_mime_type="application/json")
                    keywords_json = clean_and_parse_json(res1.text)
                    ai_kws_list = keywords_json.get("keywords", []) if isinstance(keywords_json, dict) else []
                    existing_set = {str(k.get("keyword", "")).strip().lower() for k in ai_kws_list if isinstance(k, dict)}
                    for _, row in vidiq_df.iterrows():
                        kw_orig = str(row['Keyword']).strip()
                        if kw_orig.lower() not in existing_set:
                            ai_kws_list.append({"keyword": kw_orig, "volume": int(row['Volume'])})
                            existing_set.add(kw_orig.lower())
                    st.session_state['saved_keywords'] = {"keywords": ai_kws_list}
                    st.session_state['raw_csv_keywords'] = raw_csv_keywords
                elif 'saved_keywords' not in st.session_state:
                    st.session_state['saved_keywords'] = {"keywords": [{"keyword": effective_seed, "volume": 5000}]}
                    st.session_state['raw_csv_keywords'] = [effective_seed]

            md_contents = [f.getvalue().decode("utf-8", errors="ignore") for f in detailed_md_files]
            scraped_details = parse_detailed_shopee_md(md_contents)

            st.write("👁️ Quét OCR 繁體中文 cho các sản phẩm mô tả ngắn...")
            with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
                scraped_details = list(executor.map(process_single_ocr, scraped_details))

            st.write("⚖️ Giám khảo Trưởng đang xếp đội hình Đấu Trường Top 5...")
            if avoid_top1_products.strip():
                avoid_instruction = (
                    f"- LƯU Ý LOẠI TRỪ ĐẶC BIỆT: Tuyệt đối KHÔNG xếp sản phẩm [{avoid_top1_products.strip()}] vào vị trí "
                    f"`top_1_best_overall`, hãy chọn ứng viên xuất sắc khác làm Quán quân!"
                )
            else:
                avoid_instruction = ""

            prompt3 = (
                P3_TEMPLATE_CH3.replace("{scraped_data}", json.dumps(scraped_details, ensure_ascii=False))
                .replace("{avoid_instruction}", avoid_instruction)
            )
            if specific_theme.strip() or niche_notes_saved:
                prompt3 += f"\n\nĐỊNH HƯỚNG NGÁCH & GÓC ĐỐI ĐẦU: {specific_theme} | {niche_notes_saved}"

            res3 = call_gemini_with_retry(prompt3, response_mime_type="application/json", target_model=PRO_MODEL_ID)
            top5_decision = clean_and_parse_json(res3.text)
            if isinstance(top5_decision, list):
                top5_decision = top5_decision[0]

            selected_ids = [
                top5_decision.get('top_5_alternative_1'),
                top5_decision.get('top_4_alternative_2'),
                top5_decision.get('top_3_value_for_money'),
                top5_decision.get('top_2_premium'),
                top5_decision.get('top_1_best_overall')
            ]

            final_5_data = match_selected_top5(selected_ids, scraped_details)

            # Tổng hợp bộ từ khóa SEO đầy đủ
            matched_keywords = set()
            top_15_data = st.session_state.get('top_15_json', {})
            items_15 = top_15_data.get('top_15', []) if isinstance(top_15_data, dict) else (top_15_data if isinstance(top_15_data, list) else [])
            for item in items_15:
                if isinstance(item, dict):
                    orig_pid = str(item.get('product_id', ''))
                    if orig_pid and any(orig_pid in str(sel_item.get('product_id', '')) for sel_item in final_5_data):
                        for kw in item.get('relevant_keywords', []):
                            matched_keywords.add(str(kw).strip())

            keywords_json = st.session_state['saved_keywords']
            all_kw_objs = keywords_json.get('keywords', [])
            all_kw_objs_sorted = sorted(
                all_kw_objs,
                key=lambda x: int(re.sub(r'[^\d]', '', str(x.get('volume', 0))) or 0),
                reverse=True
            )
            raw_csv_kws = st.session_state.get('raw_csv_keywords', [])
            combined_seo_kws = []
            seen_kw = set()
            for kw in list(matched_keywords) + raw_csv_kws + [k.get('keyword', '') for k in all_kw_objs_sorted]:
                kw_clean = str(kw).strip()
                if kw_clean and kw_clean.lower() not in seen_kw:
                    seen_kw.add(kw_clean.lower())
                    combined_seo_kws.append(kw_clean)

            seo_keywords_str = ", ".join(combined_seo_kws[:30])

            # Nạp Persona & Kho khẩu ngữ riêng biệt
            persona_obj = PERSONA_DICT_CH3[selected_persona]
            persona_traits_str = persona_obj["traits"]
            persona_memes_str = " ｜ ".join(persona_obj["memes"])

            if trending_memes.strip():
                meme_instruction = (
                    f"- **Khẩu ngữ & Điểm nhấn Đối đầu**: Ưu tiên lồng ghép tự nhiên ý tưởng: [{trending_memes}]. "
                    f"Đồng thời lấy cảm hứng từ tinh thần của nhân cách này: [{persona_memes_str}] để viết các câu chuyển cảnh và chốt giá cực bén."
                )
            else:
                meme_instruction = (
                    f"- **Tự do Sáng tạo Câu chốt & Khẩu ngữ Đối đầu**: "
                    f"Lấy cảm hứng từ tinh thần khẩu ngữ của nhân cách '{selected_persona}': [{persona_memes_str}]. "
                    f"Hãy biến tấu thành 2-4 câu chốt giá, câu neo giá trị đời thường (珍奶/超商咖啡) hoặc cú lật kèo sắc bén khớp sát với 5 sản phẩm thực tế (không bê nguyên xi cứng nhắc)."
                )

            st.write("✍️ Đang viết kịch bản Đấu Trường Giá Trị (2.200 - 2.550 chữ Hán, tối ưu giữ chân & chuyển đổi)...")
            prompt4 = (
                P4_TEMPLATE_CH3.replace("{final_5_data}", json.dumps(final_5_data, ensure_ascii=False))
                .replace("{refined_keywords}", seo_keywords_str)
                .replace("{seed_keywords}", effective_seed)
                .replace("{niche_notes}", niche_notes_saved if niche_notes_saved else "Đối đầu theo thang giá, giải phẫu trải nghiệm thực tế và chốt đơn rõ từng nhóm khách")
                .replace("{selected_persona}", selected_persona)
                .replace("{persona_traits}", persona_traits_str)
                .replace("{meme_instruction}", meme_instruction)
            )

            if specific_theme.strip():
                prompt4 = prompt4.replace(
                    "## ĐẦU VÀO DỰ ÁN",
                    f"## ĐẦU VÀO DỰ ÁN\n- **Góc độ đối đầu / Tệp khán giả mục tiêu**: {specific_theme}"
                )

            res4 = call_gemini_with_retry(prompt4, target_model=PRO_MODEL_ID)
            main_script = res4.text

            # 1. Điền Link Shopee thật
            for item in final_5_data:
                rank_label = item.get('ASSIGNED_RANK', '')
                if rank_label:
                    rank_num = rank_label.replace('Top ', '').strip()
                    placeholder = f"{{LINK_{rank_num}}}"
                    main_script = main_script.replace(placeholder, item.get('url', ''))

            # 2. Bù TAGS 300 - 450 ký tự theo thuật toán Battle & Decision Footprint
            main_script = enforce_tags_section_ch3(
                script_text=main_script,
                backup_keywords=combined_seo_kws,
                seed_keyword=effective_seed,
                final_5_data=final_5_data,
                min_len=300,
                max_len=450
            )

            # 3. Làm sạch thẻ TTS trong phần 4. SCRIPT
            main_script = sanitize_tts_script(main_script)

        tags_match = re.search(r'3\.\s*TAGS\s*:\s*\n?(.*?)(?=\n+\s*4\.\s*SCRIPT\s*:)', main_script, re.DOTALL)
        tags_len = len(tags_match.group(1).strip()) if tags_match else 0
        script_part = main_script.split("4. SCRIPT:")[-1] if "4. SCRIPT:" in main_script else main_script
        chinese_char_count = len(re.findall(r'[\u4e00-\u9fff]', script_part))
        est_minutes = round(chinese_char_count / 310, 1)

        st.success(
            f"🎉 Xuất kịch bản hoàn chỉnh! | "
            f"🏷️ Độ dài TAGS: **{tags_len} ký tự** (Chuẩn 300-450) | "
            f"📝 Số chữ Hán: **{chinese_char_count} chữ** (~{est_minutes} phút đọc)"
        )

        safe_filename = re.sub(r'[^\w\u4e00-\u9fff\-]+', '_', effective_seed)[:30].strip('_') or "shopee_tw"
        st.download_button(
            label="💾 Tải file Kịch Bản (.TXT)",
            data=main_script.encode("utf-8"),
            file_name=f"script_{safe_filename}.txt",
            mime="text/plain"
        )

        st.text_area("Kịch Bản Hoàn Chỉnh (Copy hoặc đưa vào Worker)", value=main_script, height=650)

        with st.expander("🔍 Xem Bảng Đối Đầu Top 5 & Lý do xếp hạng"):
            st.write("**Lý do xếp hạng của Giám khảo AI:**", top5_decision.get("reasoning", ""))
            st.write("**Danh sách Từ khóa SEO đã dùng & mở rộng:**", combined_seo_kws)
            st.json(final_5_data)