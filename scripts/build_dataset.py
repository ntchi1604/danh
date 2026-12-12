"""Write original, synthetic Vietnamese order examples; no scraped customer data."""
import csv
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app.text_features import fold_text
# Seed sentences are authored; additional cases are expanded from templates.
# Labels describe requested urgency, not product price.
TRAIN = {
    "High": """Cần giao gấp laptop trong hôm nay để kịp công việc
Đơn thuốc cấp cứu cần chuyển ngay trong hai giờ
Máy chủ bị hỏng cần thay ổ cứng khẩn cấp
Giao hỏa tốc linh kiện để sửa dây chuyền đang dừng
Khách yêu cầu xử lý ngay đơn bị giao nhầm
Đơn hàng trễ hạn nghiêm trọng cần hỗ trợ gấp
Mua máy in cần gấp trước buổi họp sáng mai
Sản phẩm bị lỗi cần đổi ngay để kịp sự kiện
Đặt thiết bị y tế khẩn cấp giao trong hôm nay
Cần ưu tiên cao đơn hàng phục vụ hội nghị ngày mai
Giao nhanh bộ phát wifi vì hệ thống đang mất kết nối
Đơn thực phẩm cho tiệc tối nay cần hỏa tốc
Laptop giao trễ cần giải quyết ngay trong ngày
Đặt đồng phục gấp cho chương trình sắp bắt đầu
Cần thay màn hình ngay vì công việc đang gián đoạn
Máy bơm nước hỏng cần linh kiện khẩn cấp
Giao bộ sạc gấp trong buổi sáng hôm nay
Hỗ trợ ngay đơn linh kiện sai mẫu gây dừng sản xuất
Đặt hoa giao gấp trước giờ khai mạc chiều nay
Ưu tiên giao nhanh tài liệu để kịp hạn chót
Đơn hàng bị thất lạc cần xử lý khẩn cấp
Khách phản ánh thiếu thiết bị thiết yếu cần bổ sung ngay
Giao cấp tốc tai nghe cho buổi thi trực tuyến hôm nay
Chuyển ngay phụ tùng để xe cứu hộ hoạt động trở lại
Đơn bị chậm nhiều ngày cần ưu tiên giải quyết gấp
Mua dây cáp khẩn cấp để khôi phục hệ thống
Đổi bàn phím bị lỗi ngay trong hôm nay
Đơn quà tặng cần giao gấp trước giờ sinh nhật
Thiết bị âm thanh phải có ngay trước lễ khai trương
Cần giao hỏa tốc giấy in vì văn phòng đã hết""",
    "Medium": """Đặt laptop giao theo lịch tiêu chuẩn của cửa hàng
Mua ba bàn phím giao trong ba ngày làm việc
Đơn hàng quần áo giao theo tiến độ thông thường
Đặt bộ văn phòng phẩm dùng cho tuần tới
Mua ghế văn phòng theo lịch giao hàng tiêu chuẩn
Đặt máy in giao trong tuần này như thông thường
Mua linh kiện máy tính phục vụ kế hoạch tuần tới
Giao tai nghe vào giờ hành chính theo lịch hẹn
Đặt thực phẩm cho gia đình giao theo lịch định kỳ
Đơn hàng sách giao tiêu chuẩn trong hai đến ba ngày
Mua màn hình mới giao theo lịch cửa hàng
Đặt bộ phát wifi cho văn phòng dùng tuần tới
Mua mười áo đồng phục giao theo lịch đã thống nhất
Giao sản phẩm mới theo tiến độ thông thường
Đơn phụ kiện điện thoại giao trong ba ngày
Đặt máy bơm nước để lắp theo lịch cuối tuần
Mua giấy in bổ sung theo lịch định kỳ hàng tháng
Giao bộ sạc vào ngày làm việc theo lịch hẹn
Đơn hàng hoa trang trí theo kế hoạch tuần tới
Đặt quà tặng giao theo dịch vụ tiêu chuẩn
Mua dây cáp dự kiến giao trong tuần như thông thường
Mua thiết bị âm thanh theo lịch giao đã xác nhận
Đơn hàng túi xách giao đúng tiến độ thông thường
Đặt đồ dùng nhà bếp dùng trong tuần tới
Mua máy tính phục vụ nhân viên mới theo kế hoạch
Đặt nước uống giao định kỳ vào thứ hai
Giao phụ tùng theo thời gian tiêu chuẩn
Mua giày thể thao giao trong ba đến năm ngày
Đặt tủ hồ sơ theo lịch hẹn tuần tới
Đơn hàng dụng cụ học tập giao theo lịch bình thường""",
    "Low": """Tham khảo laptop chưa cần giao có thể chờ
Đặt trước bàn phím dự phòng không vội nhận
Mua sách để dành có thể giao khi thuận tiện
Đặt ghế dự phòng không yêu cầu thời gian
Khách chỉ hỏi thông tin sản phẩm chưa cần mua ngay
Đơn hàng trang trí có thể gom giao cuối tháng
Mua quần áo dự trữ không gấp có thể chờ lâu
Đặt trước máy in dự phòng nhận khi có hàng
Tham khảo linh kiện chưa có kế hoạch sử dụng
Mua tai nghe để dành không vội giao
Đơn phụ kiện dự phòng giao khi thuận tiện
Đặt trước đồ dùng nhà bếp cho tháng sau không gấp
Mua giấy in dự trữ có thể gom đơn giao sau
Đặt bộ sạc dự phòng nhận lúc nào cũng được
Đơn quà tặng cho tháng sau có thể chờ
Tham khảo màn hình chỉ hỏi giá chưa cần giao
Mua hoa giả trang trí kho chưa cần sử dụng
Đặt đồng phục dự trữ không yêu cầu giao sớm
Đơn thiết bị âm thanh dự phòng giao sau cũng được
Mua dây cáp bổ sung kho không vội nhận
Đặt túi xách trước có thể chờ đợt hàng sau
Chỉ cần báo giá máy bơm chưa đặt mua ngay
Đơn hàng giày để dành giao khi tiện
Đặt tủ hồ sơ dự trữ nhận cuối tháng cũng được
Mua sách sưu tầm không yêu cầu ngày nhận
Đặt trước bộ phát wifi dự phòng có thể chờ hàng
Mua đồ trang trí để dành cho năm sau không gấp
Tham khảo máy tính chưa cần xử lý đơn ngay
Đơn văn phòng phẩm dự trữ gom giao khi thuận tiện
Đặt trước phụ tùng tồn kho không vội sử dụng""",
}
TEST = {
    "High": """Cần giao gấp máy tính trong hôm nay cho buổi thuyết trình
Đơn máy in bị giao nhầm cần xử lý ngay
Khách cần hỏa tốc bộ sạc để kịp chuyến đi tối nay
Máy chủ dừng hoạt động cần thay linh kiện khẩn cấp
Giao ngay thiết bị y tế cho tình huống cấp cứu
Đơn hàng trễ hạn cần ưu tiên giải quyết gấp""",
    "Medium": """Đặt màn hình giao theo lịch tiêu chuẩn trong tuần
Mua áo khoác giao theo tiến độ thông thường
Đơn bàn phím dùng cho tuần tới theo kế hoạch
Giao ghế vào giờ hành chính theo lịch đã hẹn
Đặt nước uống theo lịch giao định kỳ
Mua sách giao theo dịch vụ tiêu chuẩn ba ngày""",
    "Low": """Đặt laptop dự phòng không vội có thể chờ hàng
Chỉ hỏi giá tai nghe chưa cần mua ngay
Mua dây cáp dự trữ giao khi thuận tiện
Đồ trang trí dùng tháng sau không gấp
Đặt trước ghế để dành nhận cuối tháng cũng được
Tham khảo máy in chưa có nhu cầu sử dụng""",
}

# Numeric values and written-out amounts cover the same policy. The holdout
# below uses separately authored sentences and unseen values, not random rows
# from these product/template combinations.
PRODUCTS = ["laptop", "sách", "bàn học", "thuốc", "linh kiện", "quần áo",
            "hoa", "máy in", "thực phẩm", "tai nghe", "bàn phím", "tủ hồ sơ"]
LEAD_TIMES = {
    "High": ["1 giờ", "2 giờ", "6 tiếng", "12 giờ", "24 giờ", "30 phút", "1 ngày", "một ngày"],
    "Medium": ["2 ngày", "3 ngày", "4 ngày", "5 ngày", "7 ngày", "một tuần", "ba ngày", "5 ngày làm việc"],
    "Low": ["10 ngày", "14 ngày", "30 ngày", "60 ngày", "90 ngày", "100 ngày",
            "180 ngày", "365 ngày", "hai tuần", "ba tháng", "một trăm ngày", "một năm"],
}
DELIVERY_TEMPLATES = [
    "Đặt {product}, nhận hàng sau {time}",
    "Tôi muốn nhận {product} trong {time}",
    "Mua {product}, {time} nữa thì nhận hàng",
    "Khách hẹn giao {product} sau {time}",
]

EXTRA_TRAIN = {
    "High": """Nhận hàng sau 100 ngày nhưng cần xác nhận đơn ngay hôm nay
Giao sau ba tháng, riêng báo giá cần xử lý gấp trước chiều nay
Không cần giao gấp nhưng đơn bị tính tiền hai lần cần hỗ trợ ngay
Đơn đã chậm 100 ngày cần kiểm tra và hoàn tiền khẩn cấp
Đã chờ ba tháng chưa nhận hàng, đề nghị giải quyết ngay
Hàng giao hôm qua bị vỡ, cần đổi gấp trong hôm nay
Chưa nhận được thuốc, người bệnh cần dùng ngay tối nay
Đơn có 100 sản phẩm phải giao ngay trong hôm nay
Không phải tuần sau, tôi cần giao ngay bây giờ
Cần gấp giấy xác nhận dù tháng sau mới nhận hàng
Giao trước 8 giờ sáng mai để kịp chuyến bay
Mai nhận hàng nhé, cần dùng vào buổi sáng
Chiều nay nhận hàng, giúp tôi giao kịp giờ
Tối nay cần dùng, nhờ shop giao sớm
Đổi địa chỉ ngay vì shipper sắp giao nhầm
Hủy ngay đơn bị đặt trùng trước khi xuất kho""",
    "Medium": """Mua 100 chiếc áo giao tiêu chuẩn trong tuần này
Đặt 200 cuốn vở cho lớp, giao theo lịch thông thường
Tôi cần 365 chai nước, cứ theo lịch giao định kỳ
Sản phẩm bảo hành 100 ngày, giao theo lịch tiêu chuẩn
Hạn sử dụng còn 180 ngày, giao vào tuần tới
Đơn hàng trị giá 100 triệu giao theo kế hoạch bình thường
Thứ sáu tuần này tôi nhận hàng theo lịch đã hẹn
Cuối tuần giao giúp tôi theo dịch vụ tiêu chuẩn
Tuần tới nhận hàng, đúng lịch là được
Cập nhật số điện thoại cho đơn giao theo lịch thông thường
Đổi màu sản phẩm và gửi theo tiến độ tiêu chuẩn
Mỗi tuần giao một lần theo hợp đồng
Đang xử lý bình thường, kiểm tra giúp lịch giao dự kiến
Đặt thêm hàng cho văn phòng theo lịch tuần tới""",
    "Low": """Nhận hàng trong 100 ngày nữa thì sao
Không cần giao gấp, lúc nào có hàng thì gửi
Không cần xử lý khẩn cấp, tôi chỉ đang hỏi giá
Không cần giao hôm nay, tháng sau tôi mới sử dụng
Đừng giao ngay, tôi chưa có chỗ để hàng
Chưa cần nhận sớm, có thể chờ đủ hàng rồi giao
Không vội đâu, giao muộn cũng không sao
Tôi không cần hỏa tốc, chỉ mua để dự trữ
Không phải đơn khẩn, đang tham khảo giá thôi
Chỉ xem thông tin chứ chưa muốn đặt mua
Đang cân nhắc sản phẩm, chưa cần lên đơn
Giao lúc nào cũng được, không có thời hạn
Tạm hoãn đơn đến tháng sau vì chưa sử dụng
Giữ hàng tại kho đến quý sau giúp tôi
Cuối năm mới cần dùng, đặt trước để giữ chỗ
Đặt máy in cho học kỳ sau, không cần giao sớm
Mua cho năm sau nên không cần xử lý ngay
Tôi nhắc lại là không gấp, không cần ưu tiên cao
Chưa cần đổi ngay, đợi đợt bảo trì tháng tới cũng được""",
}

EXTRA_TEST = {
    "High": """Mình cần nhận pin sạc trong 18 giờ để mang đi công tác
Gửi kính bảo hộ sau 45 phút giúp tôi
Đặt găng tay, 8 tiếng nữa phải nhận được
Sáng mai cần nhận thùng hàng để kịp mở cửa
Đơn đợi 120 ngày vẫn chưa tới, yêu cầu xử lý khẩn cấp
Hàng tận quý sau mới dùng nhưng hôm nay cần xác nhận thanh toán gấp
Khong can giao gap nhung tinh nham tien, ho tro ngay giup toi
Khách đặt 100 thùng khẩu trang cần hỏa tốc trong hôm nay
Giao hàng bị thiếu, bổ sung ngay cho ca trực tối nay
Nhận sau 250 ngày nhưng sửa hóa đơn ngay để kịp quyết toán""",
    "Medium": """Tôi muốn nhận bộ chén trong 6 ngày, đúng hẹn là được
Đặt ấm trà, 4 ngày nữa nhận hàng giúp mình
Gửi đèn bàn sau hai ngày theo lịch đã thống nhất
Nhan hang sau 6 ngay theo lich hen
Mua 100 hộp bút theo tiến độ giao hàng bình thường
Máy có bảo hành 365 ngày, giao tiêu chuẩn vào tuần này
Hẹn cửa hàng chuyển thùng giấy vào tuần tới
Đơn định kỳ cho căn tin cứ theo lịch thường lệ
Tôi đặt 90 ghế, vận chuyển tiêu chuẩn như lần trước
Thay mẫu áo trong đơn và giao theo lịch thông thường""",
    "Low": """Tôi đặt bộ chén, 120 ngày nữa mới nhận hàng
Cho mình nhận đèn bàn sau 250 ngày nhé
Mình muốn nhận hàng sau một trăm ngày có được không
Nhan hang trong 100 ngay nua duoc khong shop
Giao vali sau 4 tháng để chuẩn bị chuyến đi cuối năm
Đặt vải, nhận sau 8 tuần được chứ
Chưa cần giao ngay đâu, để đến tháng sau nhé
Không cần ưu tiên gấp, khi nào nhập đủ hàng thì gửi
Mình chỉ xem giá máy ảnh, chưa có ý định mua
Hàng cho mùa hè năm sau, shop cứ gom chuyến giao khi tiện
Đồ dự trữ trong kho, chưa dùng nên không cần gửi hỏa tốc
Đơn trang trí để quý tới mới dùng, cho mình hoãn nhận
Nhận kính sau 999 ngày cũng được
Đặt trước hàng, trong 1,5 tháng nhận là được""",
}


def build_rows():
    rows = []
    seen = {}

    def add(description, label, split):
        key = fold_text(description).strip()
        if key in seen:
            if seen[key] != (label, split):
                raise ValueError(f"Conflicting label or split: {description}")
            return
        seen[key] = (label, split)
        rows.append((description, label, split))

    for split, groups in [("train", TRAIN), ("test", TEST),
                          ("train", EXTRA_TRAIN), ("test", EXTRA_TEST)]:
        for label, descriptions in groups.items():
            for description in descriptions.splitlines():
                add(description, label, split)
    for label, times in LEAD_TIMES.items():
        for product in PRODUCTS:
            for time in times:
                for template in DELIVERY_TEMPLATES:
                    add(template.format(product=product, time=time), label, "train")
    # Cover negation and operational issues for every product, without making
    # product price or the occurrence of a large quantity determine priority.
    for product in PRODUCTS:
        for label, templates in {
            "High": ["Đơn {product} trễ 100 ngày, cần xử lý gấp",
                     "Giao {product} tháng sau nhưng cần xác nhận thanh toán ngay",
                     "Đặt 100 {product} cần giao ngay hôm nay"],
            "Medium": ["Mua 100 {product}, giao theo lịch tiêu chuẩn",
                       "Đặt {product} bảo hành 100 ngày, giao bình thường",
                       "Mua {product} giao định kỳ mỗi tuần"],
            "Low": ["Mua {product} không gấp, không cần giao ngay",
                    "Không cần giao {product} hôm nay, tháng sau mới dùng",
                    "Đặt {product} dự trữ, giao khi thuận tiện",
                    "Chỉ hỏi giá {product}, chưa cần mua ngay"],
        }.items():
            for template in templates:
                add(template.format(product=product), label, "train")
    # Alternate accented/unaccented wording across templates, with no test copies.
    originals = list(rows)
    for index, (description, label, split) in enumerate(originals):
        if split == "train" and index % 3 == 0:
            unaccented = fold_text(description)
            if unaccented.strip() != description.strip().lower():
                # The normalized deduplication above intentionally treats these
                # as the same semantic example; retain a single spelling.
                rows[index] = (unaccented, label, split)
    return rows


if __name__ == "__main__":
    rows = build_rows()
    (ROOT / "data").mkdir(exist_ok=True)
    with (ROOT / "data" / "orders.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["product_description", "priority", "split"])
        writer.writerows(rows)
    counts = {split: sum(row[2] == split for row in rows) for split in ["train", "test"]}
    print(f"Wrote {counts['train']} training and {counts['test']} test examples to data/orders.csv.")
