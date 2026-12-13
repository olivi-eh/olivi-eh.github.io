title: Decade of flights: Visualization from ten years of data
description: I've been on 76 flights over the past decade. Let's generate some statistics and visualizations!
tags: travel
tags: datavis
published: 2025-06-29
modified: 2026-12-12
template: blog
---

I took my first flight on June 1, 2015 at the age of 20[^*]. Now well into June 2025, I wanted to look back on the past 10 years and see what kind of statistics I could get out of it. Please make sure your seat and tray table are in the upright position for take-off!

![View over the red instrument panel of a small plane, registration C-GBZT, of a forested hillside and a lake lined with cottages](/static/images/decade-of-flights/cessna-140.webp)
{caption: Photo I took mid-flight aboard a Cessna 140.}

[^*]: Well okay... That's not exactly true. In late-2012 I stepped aboard an old Cessna 140 held together by duct tape and fairy dust about an hour north of Quebec City, and in the summer of 2014 I hung out in the back of a Cessna 182 and climbed up 10,000 feet before jumping out of it. But my first commercial flight was in 2015 so let's run with that.

## Historical flight data

As I've mentioned in [my blog post about Obsidian](/obsidian), I take note of a lot of things. This includes flights that I've taken. I had on hand a complete list of flights that I've taken in the past, but I realized that it only contained flight numbers and dates, and nothing else. Surely the rest of the data should be available online somewhere, right?

It didn't take me long to realize that historical flight data was extremely difficult to get a hold of. Despite looking for quite some time, I wasn't able to find flight data older than 3 days that wasn't locked behind some membership-only service or a paid subscription. I ended up shelling out $25 to get access to the simple data I was looking for (departure and arrival times -- expected and actual -- and aircraft).

From there, I built a short Python script to intake my flight data and output stats and graphs. Full disclosure, I am not a stats or data vis person, but I did my best!

## Preliminary results

Using the aforementioned script, I computed a handful of interesting statistics out of the 76 flights I've taken over the past decade. Here they are:

- **Total number of flights:** 76
- **Unique cities visited:** 32
- **Unique airports visited:** 35
- **Unique airlines flown:** 11
- **Total distance flown:** 156,240 km
- **Total duration flown:** 244 hours and 15 minutes
- **Mean duration per flight:** 3 hours and 12 minutes
- **Mean distance per flight:** 2,055 km
- **Shortest distance:** 165 km
- **Longest distance:** 10,370 km
- **Shortest duration:** 44 minutes
- **Longest duration:** 13 hours and 38 minutes

Who knew that I would've spent just shy of 250 hours over the past decade stuck in airplanes! I don't think I want to know how many hours I've spent in the airports waiting for said flights, though.

## When do I travel?

Immediately, the first thing that comes to mind in the following chart is that the global pandemic of 2020 really put a pause in my own travels. I did not fly at all in either 2020 or 2021, and only by necessity during 2022 and 2023. In fact, I'm still not up to par with the amount of flying I used to do pre-2020.

![Bar chart of flights per year: 6 in 2015, none in 2016, 16 in 2017, 11 in 2018, 17 in 2019, none in 2020 and 2021, then 5 in 2022, 2 in 2023, 10 in 2024, and 9 in 2025](/static/images/decade-of-flights/flights_per_year.webp)
{caption: Number of flights per year.}

It's also fairly noticeable that I don't travel during the winter, in general. Most of my trips end up in the shoulder seasons (either May-June, or September-October).

![Bar chart of flights per month: June leads with 17 and May follows with 13; September, October, and November have 9 or 10 each; the winter months have at most 1](/static/images/decade-of-flights/flights_per_month.webp)
{caption: Number of flights per month.}

## Where do I travel?

I've lived most of my life on the east coast of Canada, which is a fairly sparsely populated area. This means that most of my flights had connections through Toronto or Montreal. It also means that a lot of these flights started or ended in Moncton, which was the city near where I grew up.

![Bar chart of flights per city: Toronto 44, Moncton 24, Montreal 12, Vancouver 10, Ottawa 7, Calgary 5, and 26 other cities with 4 or fewer](/static/images/decade-of-flights/flights_per_city.webp)
{caption: Number of flights per city.}

Consequently, the airports I've been in the most are also all Canadian (many of which have inflated numbers due to connections).

![Bar chart of flights per airport: Toronto Pearson (YYZ) 40, Moncton (YQM) 24, Montreal (YUL) 12, Vancouver (YVR) 9, Ottawa (YOW) 7, and 30 other airports with 5 or fewer](/static/images/decade-of-flights/flights_per_airport.webp)
{caption: Number of flights per airport.}

## Through which means do I travel?

This first chart is interesting. I thought for sure that the top aircraft used in my past flights would be a Boeing or an Airbus but hey, we do love that Bombardier representation!

![Bar chart of flights per aircraft: Bombardier Dash 8-400 with 25 is far ahead of the Boeing 737 MAX 8 with 7 and the Airbus A321 with 6; 18 other types have 5 or fewer](/static/images/decade-of-flights/flights_per_aircraft.webp)
{caption: Number of flights per aircraft.}

And... Yeah I'm mostly an Air Canada guy. They often offer the best availability or prices for the locations I'm interested in, so most of my flights end up through them.

![Bar chart of flights per airline: Air Canada 51, Porter 8, Flair 5, Aer Lingus 3, Flybe and Delta 2 each, and five other airlines with 1 each](/static/images/decade-of-flights/flights_per_airline.webp)
{caption: Number of flights per airline.}

## What do the flights look like?

Lastly, I was also interested in seeing what flights themselves looked like, in a bit more detail (departures, arrivals, duration, delays).

I'm not an early bird, so I tend to prefer flights that depart after 9 or 10 in the morning, and that is clearly visible on the following chart, with the bulk of my flights departing between 11am and 3pm.

![Bar chart of flights per departure hour: the busiest hours are 11:00 to 13:00, with 23 flights and a peak of 10 at 11:00, with a second bump of 7 at 20:00 and none between 01:00 and 04:00](/static/images/decade-of-flights/flights_per_departure_hour.webp)
{caption: Number of flights per departure hour.}

As for arrival, the chart looks a bit more like a bell curve, peaking at 2pm, tapering off on both sides.

![Bar chart of flights per arrival hour: spread across the day, peaking at 8 flights at 14:00, with none between 02:00 and 04:00](/static/images/decade-of-flights/flights_per_arrival_hour.webp)
{caption: Number of flights per arrival hour.}

Immediately, it's obvious that the majority of the flights I've taken are short-haul (with most being less than 3 hours long). The few exceptions at the tail-end are going to Europe pre-pandemic, or to Japan last year.

![Bar chart of flights per duration: 7 under an hour, 25 of 1 to 2 hours, 17 of 2 to 3 hours, then tapering off, with a handful over 8 hours and the longest between 13 and 14 hours](/static/images/decade-of-flights/flights_per_duration.webp)
{caption: Number of flights per duration.}

Delays were an interesting metric to chart, because naively I think of myself as fairly unlucky when it comes to flying. It feels like most of my flights are delayed. But now that I have this chart in front of me, it's undeniable that almost half of the flights I've taken in fact arrived earlier than expected. Of the delays, almost all were less than an hour.

![Bar chart of arrival delays in 30-minute bins: 33 flights arrived early, 24 were under 30 minutes late, 10 were 30 minutes to an hour late, and 9 were more than an hour late](/static/images/decade-of-flights/flights_per_arrival_delta_30m.webp)
{caption: Number of flights per arrival delay, in 30-minute steps.}

## Future improvements

That's it for now, but I'm thinking of perhaps doing another one of these every 5 years or so. There are a number of improvements I'd like to look at for next time, including:

- Better or nicer looking charts.
- Colour-coding in the charts.
- Stats on how long I stay in airports.
- Break down the "per year" chart to visualize e.g. flights per continent.
- Add some scatterplots (e.g. distance vs. duration, distance vs. delays).
- See how day of the week or time departed correlates to delays.
- Differentiate reasons for flights (e.g. vacation, work).
- Add additional charts (e.g. flights per day of the week).
- Add heatmap or flight paths overlaid on a world map.


Think of anything else I could track? Interested in chatting about this in more depth? [Get in touch](/contact)!
