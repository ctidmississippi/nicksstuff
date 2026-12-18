"""Last pass over the built Winter Agate (Nick, Dec. 18: "I just dont want any useless info").

Runs on the finished page, so it holds however the daily refresh rewrites the blocks: no motto under the title,
no "was not in the reports available" filler, no source notes in the body, and one short source line at the foot.
"""
import re

SOURCE = ('<div class="colophon">Source: FIS, IBU, ISU, FIL, IBSF, PWHL and news reports. '
          'Not affiliated with the University of Mississippi student newspaper.</div>')


def declutter(page):
    page = re.sub(r'<div class="motto">.*?</div>\s*', '', page, flags=re.S)
    page = re.sub(r'<div class="colophon">.*?</div>', SOURCE, page, count=1, flags=re.S)
    # sentences that only say something was not found
    # (a sentence here: no period outside parentheses, so "(Nov. 27-29)" stays inside its sentence)
    sent = r'(?:(?<=>)|(?<=[.;] ))(?:[^.;<(]|\([^)<]*\))*?'
    page = re.sub(sent + r'\b(?:not in the reports available|not yet listed except where shown|update automatically)[.;]?\s*', '', page)
    page = re.sub(r'(?:(?<=>)|(?<=[.;] ))see thegrandslamofcurling\.com\.\s*', '', page)
    # notes that are only about sources, or are left empty by the passes above
    page = re.sub(r'<div class="nt"><span>\s*Dates from the [^<]*</span><span></span></div>', '', page)
    page = re.sub(r'<div class="nt"><span>\s*</span><span></span></div>', '', page)
    page = re.sub(r'([.;]) +</span>', r'\1</span>', page)
    return page
