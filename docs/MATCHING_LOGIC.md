# Matching Logic

The matcher uses a deterministic eligibility gate before ranking; a match is not a promise of admission or funding.

## Tier caps

Scholarship IELTS tiers: `0` = no IELTS, `1` = 6+, `2` = 7+, `3` = 8+. Student IELTS choices cap tiers at 0, 1, 2, or 3 respectively. GPA thresholds then cap eligible tiers by target degree: Undergraduate 3.0/3.5, Master's 3.2/3.6, PhD 3.4/3.7. The final cap is the smaller cap; `not_taking` always yields tier 0. Missing GPA does not block matches.

## Filters and ranking

Require active status, target level, and `ielts_tier <= final_cap`. Apply host-country filters only when selected. Study-field matching includes scholarships tagged `General / Any Field of Study`. Legacy profile values are normalized before filtering: common degree, country, and field aliases map to catalog labels, and saved values that no longer exist in the catalog are ignored instead of producing an empty shortlist. Origin country, funding preference, and nice-to-haves are stored only. Rank by Pakistani selection ratio descending, then nearest deadline, then funding score. Selection rates are labeled estimates, never guaranteed personal probabilities.

## Empty-result fallback

If a strict profile returns no scholarships, the matcher relaxes only destination and field preferences, in that order, then both together. Level, IELTS, and GPA gates are never relaxed. The API returns those results with a `fallback` object (`applied`, `relaxed`, `message`) so the UI can explain that preferences were widened. If no scholarship survives the hard gates, the response keeps the profile-level empty message instead of blaming filters.

## Configuration

The thresholds and the optional `SEVEN_PLUS_SEES_ALL` flag will be centralized in matching configuration. Required matching tests are enumerated in the master prompt's Section 9.9.