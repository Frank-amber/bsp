import unittest

from bsp_toolkit.dfm import calc_draft_offset, check_cantilever_snapfit, check_oring_gland


class TestDFM(unittest.TestCase):
    def test_oring_gland_pass(self):
        # 2.5 mm cord in 1.95 mm deep x 3.4 mm wide static gland (~22% comp, ~74% fill)
        res = check_oring_gland(cord_diameter_mm=2.5, groove_depth_mm=1.95, groove_width_mm=3.4)
        self.assertTrue(res.overall_pass)
        self.assertAlmostEqual(res.compression_pct, 22.0, places=1)

    def test_oring_gland_overfill_fails(self):
        res = check_oring_gland(cord_diameter_mm=3.0, groove_depth_mm=2.2, groove_width_mm=3.2)
        self.assertFalse(res.overall_pass)
        self.assertFalse(res.gland_fill_ok)

    def test_draft_offset(self):
        res = calc_draft_offset(wall_height_mm=40.0, draft_angle_deg=1.5)
        self.assertAlmostEqual(res["single_side_offset_mm"], 1.0474, places=3)

    def test_snapfit_strain_check(self):
        ok_res = check_cantilever_snapfit(
            length_mm=16.0,
            thickness_mm=1.8,
            width_mm=6.0,
            deflection_mm=2.0,
            material="PC_ABS",
        )
        self.assertTrue(ok_res["pass"])
        self.assertGreater(ok_res["safety_factor"], 1.0)

        bad_res = check_cantilever_snapfit(
            length_mm=6.0,
            thickness_mm=2.5,
            width_mm=6.0,
            deflection_mm=2.5,
            material="PA66_GF30",
            tapered=False,
        )
        self.assertFalse(bad_res["pass"])


if __name__ == "__main__":
    unittest.main()
