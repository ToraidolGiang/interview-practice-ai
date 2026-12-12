"""Ví dụ cố định cho port correctness, score, reference_points. Mỗi test ghi `Java test: file:dòng`."""
import unittest
from decimal import Decimal

from evalkit.port import correctness, reference_points, score

C, P, I, M = "COVERED", "PARTIAL", "INCORRECT", "MISSING"
J = "backend/src/test/java/com/example/interviewpractice/service/scoring/"


class CorrectnessTest(unittest.TestCase):
    def test_du_moi_y_la_5(self):  # Java test: CorrectnessCalculatorTest.java:26
        self.assertEqual(correctness.score([C] * 5), 5)

    def test_khong_neu_y_nao_la_1(self):  # Java test: CorrectnessCalculatorTest.java:32
        self.assertEqual(correctness.score([M] * 3), 1)

    def test_thieu_1_trong_5_la_4(self):  # Java test: CorrectnessCalculatorTest.java:37
        self.assertEqual(correctness.score([C, C, C, C, M]), 4)

    def test_nua_so_y_la_3(self):  # Java test: CorrectnessCalculatorTest.java:44
        self.assertEqual(correctness.score([C, M]), 3)

    def test_thieu_tinh_nua_y(self):  # Java test: CorrectnessCalculatorTest.java:49
        self.assertEqual(correctness.score([C, P, P, M]), 3)

    def test_sai_tru_nang_hon_bo_sot(self):  # Java test: CorrectnessCalculatorTest.java:56
        self.assertEqual(correctness.score([C, C, M, M]), 3)
        self.assertEqual(correctness.score([C, C, I, I]), 2)

    def test_khong_xuong_duoi_1(self):  # Java test: CorrectnessCalculatorTest.java:65
        self.assertEqual(correctness.score([I, I]), 1)

    def test_moi_loi_kien_thuc_tru_nua_y(self):  # Java test: CorrectnessCalculatorTest.java:70-75
        full = [C] * 4
        self.assertEqual(correctness.score(full, 0), 5)
        self.assertEqual(correctness.score(full, 1), 5)  # 3,5/4=0,875 -> 1+HALF_UP(3,5)=5 (round() Python cho 4)
        self.assertEqual(correctness.score(full, 2), 4)
        self.assertEqual(correctness.score(full, 4), 3)

    def test_loi_nhieu_va_loi_am(self):  # Java test: CorrectnessCalculatorTest.java:79-83
        self.assertEqual(correctness.score([C], 5), 1)
        with self.assertRaises(ValueError):
            correctness.score([C], -1)

    def test_khong_co_y_thi_loi(self):  # Java test: CorrectnessCalculatorTest.java:86
        with self.assertRaises(ValueError):
            correctness.score([])

    def test_verdict_la_khong_hop_le(self):  # không có trong Java (enum chặn ở biên kiểu)
        with self.assertRaises(ValueError):
            correctness.score(["covered"])


class ScoreTest(unittest.TestCase):
    @staticmethod
    def beh(r, s, d):
        return [("RELEVANCE", r), ("STRUCTURE", s), ("DEPTH", d)]

    def test_vi_du_openapi_57_5_va_55_6(self):  # Java test: ScoreCalculatorTest.java:33
        out = score.calculate("BEHAVIORAL", self.beh(4, 3, 3), Decimal("4.0"), False)
        self.assertEqual(out.total_score, Decimal("57.5"))
        self.assertEqual(out.content_score, Decimal("55.6"))

    def test_thieu_delivery_chia_lai_theo_10_phan_9(self):  # Java test: ScoreCalculatorTest.java:41
        out = score.calculate("BEHAVIORAL", self.beh(4, 3, 3), None, False)
        self.assertEqual(out.total_score, Decimal("55.6"))
        self.assertEqual(out.content_score, Decimal("55.6"))

    def test_content_khong_doi_khi_delivery_doi(self):  # Java test: ScoreCalculatorTest.java:50
        low = score.calculate("BEHAVIORAL", self.beh(4, 3, 3), Decimal("1.0"), False)
        high = score.calculate("BEHAVIORAL", self.beh(4, 3, 3), Decimal("5.0"), False)
        self.assertEqual(low.content_score, high.content_score)
        self.assertLess(low.total_score, high.total_score)

    def test_toi_da_va_toi_thieu(self):  # Java test: ScoreCalculatorTest.java:60
        self.assertEqual(score.calculate("BEHAVIORAL", self.beh(5, 5, 5), Decimal("5.0")).total_score,
                         Decimal("100.0"))
        self.assertEqual(score.calculate("BEHAVIORAL", self.beh(1, 1, 1), Decimal("1.0")).total_score,
                         Decimal("0.0"))

    def test_technical_dung_trong_so_correctness(self):  # Java test: ScoreCalculatorTest.java:68
        criteria = [("RELEVANCE", 5), ("STRUCTURE", 5), ("DEPTH", 5), ("CORRECTNESS", 1)]
        self.assertEqual(score.calculate("TECHNICAL", criteria, None).total_score, Decimal("61.1"))

    def test_off_topic_chan_tai_30_chi_khi_tren_nguong(self):  # Java test: ScoreCalculatorTest.java:77
        self.assertEqual(score.calculate("BEHAVIORAL", self.beh(5, 5, 5), Decimal("5.0"), True).total_score,
                         Decimal("30.0"))
        self.assertEqual(score.calculate("BEHAVIORAL", self.beh(1, 1, 1), Decimal("5.0"), True).total_score,
                         Decimal("10.0"))

    def test_off_topic_khong_doi_content(self):  # Java test: ScoreCalculatorTest.java:86
        out = score.calculate("BEHAVIORAL", self.beh(5, 5, 5), Decimal("5.0"), True)
        self.assertEqual(out.content_score, Decimal("100.0"))

    def test_half_up_17_75_thanh_17_8(self):  # Java test: ScoreCalculatorTest.java:93 (round() Python cho 17.8 hay 17.7 tùy float)
        out = score.calculate("INTRO", [("RELEVANCE", 1), ("STRUCTURE", 1), ("DEPTH", 3)], Decimal("1.1"))
        self.assertEqual(out.total_score, Decimal("17.8"))
        self.assertEqual(out.total_score.as_tuple().exponent, -1)

    def test_lam_tron_xuong_khi_duoi_nam_nam(self):  # Java test: ScoreCalculatorTest.java:102
        out = score.calculate("SITUATIONAL", [("RELEVANCE", 3), ("STRUCTURE", 2), ("DEPTH", 2)], None)
        self.assertEqual(out.total_score, Decimal("31.9"))

    def test_thieu_hoac_thua_tieu_chi_thi_loi(self):  # Java test: ScoreCalculatorTest.java:110
        with self.assertRaises(ValueError):
            score.calculate("BEHAVIORAL", [("RELEVANCE", 3), ("STRUCTURE", 3)], None)
        with self.assertRaises(ValueError):
            score.calculate("BEHAVIORAL", self.beh(3, 3, 3) + [("CORRECTNESS", 3)], None)
        with self.assertRaises(ValueError):
            score.calculate("BEHAVIORAL", self.beh(3, 3, 3) + [("DEPTH", 3)], None)

    def test_diem_ngoai_1_den_5_thi_loi(self):  # Java test: ScoreCalculatorTest.java:120
        for bad in (0, 6):
            with self.assertRaises(ValueError):
                score.calculate("BEHAVIORAL", self.beh(bad, 3, 3), None)


class ReferencePointsTest(unittest.TestCase):
    def test_tach_theo_dong_va_bo_tien_to(self):  # Java test: ReferencePointsTest.java:13
        ref = "- Độ sâu tối đa của cây\n- Số mẫu tối thiểu để chia nút\n* Gini hoặc entropy\n• Số đặc trưng tối đa\n"
        self.assertEqual(reference_points.parse(ref), ["Độ sâu tối đa của cây", "Số mẫu tối thiểu để chia nút",
                                                       "Gini hoặc entropy", "Số đặc trưng tối đa"])

    def test_bo_so_thu_tu_dong_trang_va_crlf(self):  # Java test: ReferencePointsTest.java:20
        self.assertEqual(reference_points.parse("1. Một ý\r\n\r\n2) Hai ý\r\n  3. Ba ý "),
                         ["Một ý", "Hai ý", "Ba ý"])

    def test_khong_gach_dau_dong(self):  # Java test: ReferencePointsTest.java:26
        self.assertEqual(len(reference_points.parse("Ý thứ nhất\nÝ thứ hai")), 2)
        self.assertEqual(reference_points.parse("Chỉ một ý duy nhất"), ["Chỉ một ý duy nhất"])

    def test_none_hoac_trang_thi_rong(self):  # Java test: ReferencePointsTest.java:32
        self.assertEqual(reference_points.parse(None), [])
        self.assertEqual(reference_points.parse("  \n \n"), [])

    def test_toi_da_10_y(self):  # Java test: ReferencePointsTest.java:38
        points = reference_points.parse("\n".join("- ý %d" % i for i in range(1, 15)))
        self.assertEqual(len(points), reference_points.MAX_POINTS)
        self.assertEqual(points[9], "ý 10")


if __name__ == "__main__":
    unittest.main()
