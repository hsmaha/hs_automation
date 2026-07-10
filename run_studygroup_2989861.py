"""One-off run: log in to Study Group, open application for student 2989861, stay on the page."""

import os

os.environ["HEADLESS"] = "false"

from src.service import run_studygroup
from src.main import print_result

result = run_studygroup(app_id="2989861", keep_open=True)
print_result(result)
