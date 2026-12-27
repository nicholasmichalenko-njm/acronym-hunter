"""4.354.0 (RL-A): a number shows as Excel shows it, so a redline strikes what the person sees."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import sheetformat as SF

WANT = [(1250.5, "$#,##0.00", "$1,250.50"), (0.075, "0.0%", "7.5%"), (-12, "#,##0;(#,##0)", "(12)"), (-12, "0", "-12"), (0, '0;-0;"none"', "none"),
        (1250000, "#,##0,", "1,250"), (5, "000", "005"), (1.5, "#.##", "1.5"), (2, "#.##", "2."), (3.14159, "0.00", "3.14"), (12.0, "General", "12"),
        (0.1 + 0.2, "General", "0.3"), (12, '0 "days"', "12 days"), (1234.5, '_($* #,##0.00_);_($* (#,##0.00);_($* "-"??_);_(@_)', "$1,234.50"),
        (1234.5, '[$€-2] #,##0.00', "€ 1,234.50"), (2.675, "0.00", "2.68"), (0.5, "#,##0.0", "0.5"), (123456, "0.00E+00", "1.23E+05")]
DATES = [(46371, "m/d/yyyy", "12/15/2026"), (46371.5625, "h:mm AM/PM", "1:30 PM"), (46371, "mmmm d, yyyy", "December 15, 2026"), (46371, "d-mmm-yy", "15-Dec-26"),
         (0.0625, "hh:mm:ss", "01:30:00"), (46371, "[$-409]ddd m/d", "Tue 12/15")]
bad = [(x, f, SF.number(x, f), w) for x, f, w in WANT if f != "General" and SF.number(x, f) != w] + \
      [(x, SF.general(x), w) for x, f, w in WANT if f == "General" and SF.general(x) != w] + \
      [(x, f, SF._date(x, f, SF.CALENDAR_WINDOWS_1900), w) for x, f, w in DATES if SF._date(x, f, SF.CALENDAR_WINDOWS_1900) != w]
print("SHEETFORMAT4354", "OK" if not bad else f"FAIL {bad}", f"({len(WANT) + len(DATES)} formats)")
sys.exit(1 if bad else 0)
