# Scoring

These cutoffs come from one small account. They are a starting point, not platform rules. `keepdrop.py` replaces the skip rate cutoffs with the account's own best and worst third once a platform has 12 scored posts.

## When to read a post

Take a first look at 24 hours and decide at 48. Slow platforms can take longer.

## The hook: skip rate

Skip rate is the share of viewers who leave in the first few seconds. If your app shows a 3 second hold instead, skip rate is 100 minus the hold.

| Skip rate | What to do |
|---|---|
| Under 40% | Save this opening. Use its shape on the next 3 posts with new topics |
| 40 to 59% | Keep the topic, sharpen the hook |
| 60% or more | Change the first frame and the first line before using the topic again |

Under 50 views, don't read it at all.

## The video: percent watched

Percent watched is average watch time divided by length. For videos of 15 to 30 seconds, aim for 40%.

- Low skip but under 25% watched: the hook is fine. Fix the middle.
- High skip and low watched: fix the hook first. The middle hasn't had a fair test.

## The ask: saves, sends and real comments

Read the number that matches the ask. Spam and your own replies don't count as comments. Give each type of ask at least 3 posts before you decide.

## How many views a test needs

Small samples swing a lot. Two identical videos with 50 views each can land 10 or more points apart by luck.

| Gap in skip rate | Views needed on each version |
|---|---|
| 10 points | About 200 |
| 15 points | About 90 |
| 20 points | About 50 |

A version wins when both are true:

1. The gap is at least 10 points.
2. Both versions have enough views for that gap.

Anything else is a tie or too early. Run it again in a different slot. These counts are a rough guide, since the same person can view a post twice.

Those numbers fit two posts. They tell you which of those two did better, and nothing about the next one.

## Testing a type, not a pair

To learn if a kind of hook or look works for you, compare groups of posts. Use new topics and new footage each time.

| Posts of each type | What it takes | How often luck does that |
|---|---|---|
| 3 | Every post of one type beats every post of the other | About 1 in 10. Call it a lead |
| 4 or more | The same | About 1 in 35 or less. Call it a win |

The middle posts should also be at least 10 points apart. If the groups overlap, it's a tie so far.

In the CSV, give the posts the same `test` name and use the type as the `version`. The script does the rest.

## Held back is not the same as lost

Instagram says a trial reel may get limited reach if it detects that you've shared the same content before. It doesn't say how close is too close, and we found no official word on normal reels.

- Don't test by posting the same video twice on one platform with a new opening. A held back copy looks like a losing test.
- If one version sits near zero while the others climb, don't score it. Check the app for a notice, and run the test again with new footage.
- Write a new caption every time.

## Reading a retention curve

Go in order and fix only the first big drop.

1. **Seconds 0 to 3.** A cliff means the hook or first frame.
2. **Seconds 3 to 10.** A steep slide means a slow setup. Cut the line that explains what they're looking at.
3. **The middle.** A slow slide is normal. A sudden step down means one bad moment. Open the video at that second.
4. **A bump up.** People replayed it. Put that moment earlier next time, or make a video about it.
5. **The end.** A drop before the last line means it already felt over. End sooner.
