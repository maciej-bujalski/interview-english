"""Polski czas. Serwer w chmurze liczy w UTC, więc bez tego nowy dzień (plan, seria, powtórki) zaczynał się o 1:00 albo 2:00."""

import os
import time


def ustaw_polski_czas() -> None:
    os.environ["TZ"] = "Europe/Warsaw"
    if hasattr(time, "tzset"):  # na Windowsie nie ma tzset, ale tam zegar i tak jest lokalny
        time.tzset()
