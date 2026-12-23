import unittest

from clash_config_doctor.checker import check_text

VALID = """\
mixed-port: 7890
proxies:
  - name: Tokyo-01
    type: socks5
    server: 203.0.113.10
    port: 1080
  - name: Seoul-01
    type: socks5
    server: 203.0.113.11
    port: 1080
proxy-groups:
  - name: Proxy
    type: select
    proxies:
      - Tokyo-01
      - Seoul-01
      - DIRECT
rules:
  - MATCH,Proxy
"""


class CheckTextTests(unittest.TestCase):
    def test_valid_config_passes(self):
        report = check_text(VALID)
        self.assertTrue(report.ok, report.findings)
        self.assertEqual(report.proxy_names, ["Tokyo-01", "Seoul-01"])
        self.assertEqual(report.group_names, ["Proxy"])

    def test_duplicate_proxy_name_is_an_error(self):
        report = check_text(VALID.replace("Seoul-01", "Tokyo-01"))
        self.assertFalse(report.ok)
        self.assertTrue(any("duplicate" in f.message for f in report.errors))

    def test_unknown_group_reference_is_an_error(self):
        report = check_text(VALID.replace("- Seoul-01\n      - DIRECT", "- Missing\n      - DIRECT"))
        self.assertFalse(report.ok)
        self.assertTrue(any("unknown proxy" in f.message for f in report.errors))

    def test_bad_port_is_an_error(self):
        report = check_text(VALID.replace("port: 1080", "port: 70000", 1))
        self.assertFalse(report.ok)
        self.assertTrue(any("outside 1-65535" in f.message for f in report.errors))

    def test_missing_field_is_an_error(self):
        report = check_text(VALID.replace("    server: 203.0.113.10\n", ""))
        self.assertFalse(report.ok)
        self.assertTrue(any("'server'" in f.message for f in report.errors))

    def test_tab_indentation_is_an_error(self):
        report = check_text(VALID.replace("    type: socks5", "\ttype: socks5", 1))
        self.assertFalse(report.ok)
        self.assertTrue(any("tab" in f.message for f in report.errors))

    def test_placeholder_is_a_warning(self):
        report = check_text(VALID.replace("203.0.113.10", "YOUR_SERVER_HERE"))
        self.assertTrue(report.ok)
        self.assertTrue(any("placeholder" in f.message for f in report.warnings))

    def test_missing_proxies_section_is_an_error(self):
        report = check_text("mixed-port: 7890\n")
        self.assertFalse(report.ok)


if __name__ == "__main__":
    unittest.main()
