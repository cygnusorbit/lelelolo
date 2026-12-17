"""Patch 243: billing test expects the currency's own sign for non-baht prices."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from _patchlib import Patch
p = Patch("243_billing_test_money")
p.replace_once("packages/types/src/billing.test.ts", "expect(formatPlanPrice(1000, 'USD')).toBe('10.00 USD');", "expect(formatPlanPrice(1000, 'USD')).toBe('$10');\n    expect(formatPlanPrice(1050, 'USD')).toBe('$10.50');\n    expect(formatPlanPrice(5000, 'JPY')).toBe('¥5,000');")
p.apply()
