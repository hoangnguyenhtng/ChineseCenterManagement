import re

from django.utils import timezone


def generate_code(model, prefix, *, date_scoped=False, digits=4):
    """
    Sinh mã tuần tự dễ đọc và không thay đổi mã đã có.

    Ví dụ:
    - date_scoped=True: LD-202607-0001
    - date_scoped=False: GV-0001

    Unique constraint trên từng model là lớp bảo vệ cuối cùng chống trùng mã.
    """
    if date_scoped:
        scope = timezone.localdate().strftime("%Y%m")
        base = f"{prefix}-{scope}-"
    else:
        base = f"{prefix}-"

    suffix_pattern = re.compile(rf"^{re.escape(base)}(\d{{{digits}}})$")
    latest_codes = (
        model._default_manager.filter(code__startswith=base)
        .order_by("-code")
        .values_list("code", flat=True)[:20]
    )

    highest = 0
    for code in latest_codes:
        match = suffix_pattern.match(code)
        if match:
            highest = max(highest, int(match.group(1)))

    number = highest + 1
    while True:
        candidate = f"{base}{number:0{digits}d}"
        if not model._default_manager.filter(code=candidate).exists():
            return candidate
        number += 1

