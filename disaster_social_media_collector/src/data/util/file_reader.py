
from pathlib import Path
submissions_path_drive = Path("D:\\Submission_Filtered")
comments_path_drive = Path("D:\\comments_filtered")
submissions_date_filtered_aug = submissions_path_drive / "RS_2017-08_filtered.ndjson"
comments_filtered_aug = comments_path_drive / "RC_2017-08_filtered.ndjson"

file = "C:\\Users\\MCerr\\CSCourses\\MQP\\disaster-awareness-mqp-2026\\disaster_social_media_collector\\data_store\\submissions_filtered\\RS_keyword_filtered_2026-11-19_05-44-01.ndjson"
num_lines = 1000

with open(file, "r", encoding="utf-8") as f:
    for i, line in enumerate(f):
        if i >= num_lines:
            break
        print(line, end="")