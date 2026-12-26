# How Blue Dog found a job on the Columbia

I wanted to learn more about sailing. I also wanted an excuse to try SysML v2, the new version of the Systems Modeling Language, on a real project. Building a little boat that could sail itself seemed like a good way to get into trouble with both.

I named the boat after Ozzy, my blue heeler. He was small, independent and full of ideas of his own. Ozzy has since passed away. I’m glad I still get to see those ears every time I look at the Blue Dog logo.

## Microtransat, Gorge style

What I really wanted to try was my own version of Microtransat, the challenge of sending an autonomous sailboat across the Atlantic. I had a perfectly good stretch of water much closer to home. What would an even more micro “trans-Gorge” look like?

I borrowed the idea for a course from the Gorge Blowout and added a return leg. I’d launch at Bingen, sail down the Columbia to buoy 16 near Stevenson, turn around and sail home. On a typical westerly day the current would help on the way out, but the boat would have to tack into the wind. Turn the boat around and suddenly it has all that wind behind it and a river to climb.

![The proposed round trip down the Columbia River Gorge from Bingen to Stevenson and back.](figures/gorge-course-map.svg)

*My [original challenge](archive.md). The turn at Stevenson was where I’d find out whether I’d built a boat that could get home. Map based on NOAA electronic navigational charts.*

## How much boat does a bigger sail need?

I started sketching a test boat in SolidWorks. I wanted to see what I could print at home, how to build a rigid wing and how to get the boat to steer itself.

![Early SolidWorks design with a translucent hull, a tall ribbed wing and a deep ballasted keel.](figures/testbed-solidworks.png)

*The [first sketch in SolidWorks](https://github.com/DavidIngraham/sv-blue-dog/blob/c53c0a0b0a1592aa0a36d604fa02bdfaff5d351c/projects/boat_assembly/cad/SV%20Bluedog.SLDASM). I got a lot further with the shape of the boat than I did with deciding how big it ought to be.*

A little more wing might get me home against the current. It would also give the wind more leverage to knock the boat over. So I’d add ballast. Now the hull had to carry more weight, and I was back to wondering whether I had enough wing. I went around that loop enough times that I stalled out.

Here was a problem I could try to untangle with SysML. I could write down what the boat had to do, connect the parts of the design that depended on one another and put calculations alongside them. If I changed the wing, I wanted to be able to follow that change all the way to the trip home.

I’m also curious how far I can get building a boat with software agents. I can ask an agent to try a dozen variations on a keel. It’s a lot easier to make sense of the answers if I can tell which boat each keel went on and what I was trying to accomplish with it.

## An evening in Hood River

On December 9, 2026, I went to a [Sense of Place talk about harmful algal blooms in the Columbia](https://www.columbiariverkeeper.org/event/sense-of-place-whats-blooming-in-the-columbia-river-and-why-should-you-care/) by Columbia Riverkeeper’s Lorri Epstein and Miles Johnson.

Until then I’d spent a lot of time thinking about what the river would do to my boat. I came away wondering what I could learn about the river *with* the boat.

Suppose I measure water temperature near shore in the morning and find warmer water farther out in the afternoon. How much of that difference is where I was, and how much is what happened in the hours between visits? I could sail the same short line several times a day and compare each trip with an instrument that stays put.

That’s a job I’d like to give Blue Dog. It changes even the simplest decisions. For the trip to Stevenson I could pick a good day to sail. If I’m trying to understand what happens on a still afternoon, that’s exactly when I’d like the boat to be out there taking measurements.

## When the wind dies

I still want to sail. I’d like to [sail out to the study area and back](simulation-studies.md#can-the-boat-get-to-the-reach-and-back), and I want to know how much longer wind power could keep an instrument on the water. I’m also willing to try a small motor if it gets me an observation I’d otherwise miss. Every watt-hour I spend doing that comes out of the budget for the next visit.

My [working design, SC-01](results.md), has a removable battery and space for a small underwater laboratory that I can change in the workshop. I want to be able to launch and recover the boat on my own. The next thing I need to work out with someone who studies the river is **which measurement would be worth coming back for** and how to check it against an independent sample.

## Try fitting the lab into the boat

I want a smooth keel that sheds weeds, with the instruments tucked inside and the ballast low down. Give the front of the keel more sweep and the weeds have a gentler slope to slide along. But what happens to the room for ballast?

Try changing the sweep from 36° to 40° and then shortening the keel. The drawing follows the [H1 hull study](simulation-studies.md#what-does-the-hull-change). Each of the 27 shapes carries the same trial load, including a kilogram for the lab. The dashed outline is the dry tray’s path through the deck. The gold panel is the [removable sensor face](structures-and-recovery.md#where-does-the-science-payload-go). It comes out towards you from the port side. I checked the detailed fit on the original hull only. The initial stability value, GM, describes the tendency to come upright after a small tilt. A negative margin rules out a shape. Even a shape that passes still needs a [physical trial](validation-plan.md#will-weed-slide-clear).

```science-explorer
{"view":"hull"}
```

[How I size the keel](sizing.md) · [How I’d run a campaign](architecture.md)

---

Continue with [Which observations would help?](ecological-sampling.md).
