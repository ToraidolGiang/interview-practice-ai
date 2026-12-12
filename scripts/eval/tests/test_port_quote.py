"""Ví dụ cố định cho port quote. Mỗi test ghi `Java test: file:dòng` (QuoteValidatorTest.java)."""
import unittest

from evalkit.port.quote import CriterionScore, check, is_supported, normalize

TRANSCRIPT = "Lúc đó, nhóm bị trễ tiến độ hai tuần! Tôi đã chia lại việc."  # Java test: QuoteValidatorTest.java:13


def one(score, quote):  # Java test: QuoteValidatorTest.java:20-22
    return check([CriterionScore("DEPTH", score, "r", quote, False)], TRANSCRIPT).criteria[0]


class QuoteTest(unittest.TestCase):
    def test_nguyen_van_giu_diem(self):  # Java test: QuoteValidatorTest.java:26
        c = one(4, "nhóm bị trễ tiến độ hai tuần")
        self.assertEqual((c.score, c.quote_invalid), (4, False))

    def test_hoa_thuong_khoang_trang_dau_cau(self):  # Java test: QuoteValidatorTest.java:33
        self.assertFalse(one(5, "  LÚC   ĐÓ nhóm,  bị trễ -- tiến độ... ").quote_invalid)
        self.assertEqual(one(3, "Tiến độ hai tuần. Tôi đã chia lại việc").score, 3)

    def test_khac_dang_unicode_nfd_van_hop_le(self):  # Java test: QuoteValidatorTest.java:39
        nfd = "nhóm bị trễ"  # "ó" tổ hợp o + U+0301
        self.assertFalse(one(4, nfd).quote_invalid)
        self.assertFalse(one(4, "nhóm bị trễ").quote_invalid)

    def test_d_gach_khong_bi_nuot_va_hoa_thuong(self):  # Java test: QuoteValidatorTest.java:33 (Đ/đ), :39
        self.assertEqual(normalize("ĐÓ, Đã"), "đó đã")
        self.assertEqual(normalize("Đ"), "đ")
        self.assertFalse(one(4, "LÚC ĐÓ nhóm bị trễ").quote_invalid)

    def test_category_l_n_giu_lai_so_va_chu(self):  # Java test: QuoteValidatorTest.java:33 (dấu câu -> khoảng trắng)
        self.assertEqual(normalize("  A1-b_c.. 2024!  "), "a1 b c 2024")
        self.assertEqual(normalize("x y\ttz"), "x y tz")  # NBSP/tab là khoảng trắng lạ
        self.assertEqual(normalize(None), "")

    def test_quote_bia_bi_ha_ve_2_va_gan_co(self):  # Java test: QuoteValidatorTest.java:45
        c = one(4, "chúng tôi đã tăng doanh thu gấp ba")
        self.assertEqual((c.score, c.quote_invalid), (2, True))

    def test_diem_3_tro_len_thieu_quote_bi_ha(self):  # Java test: QuoteValidatorTest.java:52
        self.assertEqual(one(3, None).score, 2)
        self.assertTrue(one(5, "").quote_invalid)
        self.assertTrue(one(3, " ... ").quote_invalid)
        self.assertTrue(one(3, " … ").quote_invalid)

    def test_diem_1_2_giu_nguyen_ke_ca_quote_sai(self):  # Java test: QuoteValidatorTest.java:59
        low = one(2, "bịa hoàn toàn")
        self.assertEqual((low.score, low.quote_invalid), (2, False))
        self.assertEqual(one(1, None).score, 1)

    def test_dem_so_tieu_chi_bi_ha_va_nguong_qua_nua(self):  # Java test: QuoteValidatorTest.java:67
        mk = lambda s, q: CriterionScore("DEPTH", s, "r", q, False)
        checked = check([mk(4, "nhóm bị trễ"), mk(4, "bịa"), mk(3, "bịa nữa"), mk(2, "bịa")], TRANSCRIPT)
        self.assertEqual(checked.invalid_count, 2)
        self.assertFalse(checked.more_than_half_invalid())  # 2/4 đúng một nửa
        self.assertTrue(check([mk(4, "bịa"), mk(4, "bịa"), mk(4, "nhóm")], TRANSCRIPT).more_than_half_invalid())

    def test_nhieu_mai_noi_bang_ba_cham_hop_le_khi_qua_nua(self):  # Java test: QuoteValidatorTest.java:80
        self.assertFalse(one(4, "Lúc đó, nhóm bị trễ... tôi chia việc hai tuần... Tôi đã chia lại việc").quote_invalid)
        self.assertEqual(one(4, "nhóm bị trễ tiến độ … Tôi đã chia lại việc").score, 4)  # ký tự …

    def test_hai_cham_cung_la_dau_tach(self):  # Java test: QuoteValidatorTest.java:80 (regex \.{2,})
        self.assertFalse(one(4, "nhóm bị trễ tiến độ..Tôi đã chia lại việc").quote_invalid)

    def test_mot_cham_khong_phai_dau_tach(self):  # Java: QuoteValidator.java:31 (\.{2,}); '.' đơn thành khoảng trắng
        self.assertEqual(normalize("a.b"), "a b")

    def test_nhieu_mai_bia_van_bi_ha(self):  # Java test: QuoteValidatorTest.java:88
        c = one(4, "doanh thu tăng gấp ba... khách hàng rất hài lòng... Tôi đã chia lại việc")
        self.assertEqual((c.score, c.quote_invalid), (2, True))

    def test_mai_ngan_duoi_3_tu_bi_bo_qua_khi_con_mai_dai(self):  # Java test: QuoteValidatorTest.java:95
        self.assertFalse(one(4, "nhóm bị trễ tiến độ hai tuần... xyz").quote_invalid)

    def test_hai_mai_mot_dung_mot_sai_van_bi_ha(self):  # Java test: QuoteValidatorTest.java:100
        self.assertTrue(one(4, "nhóm bị trễ tiến độ... doanh thu tăng gấp ba").quote_invalid)

    def test_transcript_rong_thi_moi_quote_deu_sai(self):  # Java test: QuoteValidatorTest.java:105
        c = check([CriterionScore("DEPTH", 4, "r", "abc", False)], None).criteria[0]
        self.assertTrue(c.quote_invalid)
        self.assertFalse(is_supported("abc", ""))


if __name__ == "__main__":
    unittest.main()
