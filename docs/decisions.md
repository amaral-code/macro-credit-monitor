# Decisions and limits

**What the 12-month survey covers.** The inflation of a month is published in the following month. A survey at the end of November therefore covers November to October. The monthly forecasts of five days were compounded over different windows to check this, and the test was not conclusive: this window was the closest on two days out of five, with differences of about 0.1 point. So the study was repeated with the window one month later: the average miss changes from 1.80 to 1.86 points and the conclusions stay.

**The date of each Copom meeting comes from the survey.** Focus stops asking about a meeting on the day it happens, so the last answer gives the date. No calendar typed by hand.

**Selic: the meeting closest to 12 months ahead.** The survey asks about meetings, not months. The realised rate is the target six days after the meeting. The survey by meeting starts with the meetings of 2006.

**Simple rules first.** Last 12 months, official target, and unchanged rate. Each uses only what was public on the day of the survey.

**A range from the survey's own errors.** The spread between analysts is a poor guide: they tend to agree and miss together. The range uses the 10% and 90% points of the errors already known on each day, and was then tested forward.

**All surveys since 2001, and the last ten years apart.** 2002 is a real shock and stays in. Removing it would make the range look safer than it is.

**Parquet inside the repository.** The project is small (under 1 MB). One file per year means that only the current year changes. For larger data this would be a bucket.

**The README does not change every day.** It quotes a study with a fixed date, kept in `results/`. Only the dashboard moves.

**Static page instead of Streamlit or Power BI.** A page that never sleeps and needs no login. The daily job publishes it.
