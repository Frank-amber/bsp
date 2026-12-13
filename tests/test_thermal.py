import unittest

from bsp_toolkit.thermal import (
    SemiconductorSpec,
    estimate_forced_heatsink_rth,
    solve_thermal_network,
)


class TestThermal(unittest.TestCase):
    def setUp(self):
        self.sic_spec = SemiconductorSpec(
            rds_on_25c_ohm=0.040,
            rds_temp_coeff=0.0045,
            e_on_mj=0.30,
            e_off_mj=0.18,
            v_ref_v=600.0,
            i_ref_a=20.0,
            r_th_jc_c_per_w=0.65,
            tj_max_c=150.0,
        )

    def test_coupled_thermal_solution_within_limits(self):
        res = solve_thermal_network(
            spec=self.sic_spec,
            i_rms_a=15.0,
            v_bus_v=540.0,
            f_sw_hz=16000.0,
            r_th_cs_c_per_w=0.25,
            r_th_sa_c_per_w=0.22,
            t_ambient_c=40.0,
            num_switches=6,
        )
        self.assertTrue(res.within_limits)
        self.assertGreater(res.t_junction_c, res.t_case_c)
        self.assertGreater(res.t_case_c, res.t_sink_c)
        self.assertGreater(res.t_sink_c, 40.0)

    def test_excessive_load_flags_thermal_violation(self):
        res = solve_thermal_network(
            spec=self.sic_spec,
            i_rms_a=45.0,
            v_bus_v=600.0,
            f_sw_hz=20000.0,
            r_th_cs_c_per_w=0.35,
            r_th_sa_c_per_w=0.60,
            t_ambient_c=50.0,
            num_switches=6,
        )
        self.assertFalse(res.within_limits)
        self.assertLess(res.thermal_margin_c, 0.0)

    def test_forced_heatsink_faster_air_lowers_rth(self):
        slow = estimate_forced_heatsink_rth(
            fin_count=16,
            fin_height_mm=30.0,
            fin_length_mm=140.0,
            channel_gap_mm=5.0,
            air_velocity_m_s=1.5,
        )
        fast = estimate_forced_heatsink_rth(
            fin_count=16,
            fin_height_mm=30.0,
            fin_length_mm=140.0,
            channel_gap_mm=5.0,
            air_velocity_m_s=5.0,
        )
        self.assertLess(fast["r_th_sa_c_per_w"], slow["r_th_sa_c_per_w"])


if __name__ == "__main__":
    unittest.main()
