import json
from pathlib import Path

input_file = Path(
    r"C:\Users\MCerr\CSCourses\MQP\MQPmainRepo\reddit\submissions\filtered\RS_2017-08_filtered.ndjson"
)

subreddit_set = set()
missing_subreddit = 0

with open(input_file, "r", encoding="utf-8") as infile:
    for line_number, line in enumerate(infile, start=1):
        if not line.strip():
            continue

        post = json.loads(line)

        subreddit = post.get("subreddit")

        if subreddit is None:
            missing_subreddit += 1
            print(f"Missing subreddit at line {line_number}: {post.get('id', 'Unknown ID')}")
            continue

        subreddit_set.add(subreddit)

print("\nUnique subreddits:")
print(",\n".join(sorted(subreddit_set)))

print(f"\nTotal unique subreddits: {len(subreddit_set)}")
print(f"Records missing subreddit: {missing_subreddit}")