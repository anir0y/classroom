---
title: "TryHackMe Searchlight IMINT: Geolocating Images and a Video"
date: 2026-12-31T11:37:00+05:30
lastmod: 2026-12-31T11:37:00+05:30
author: Animesh Roy
avatar: /img/avatar.jpeg
authorlink: https://anir0y.in
featureimage: img/thm-searchlight/00-thumbnail.png

categories:
  - TryHackMe
tags:
  - tryhackme
  - thm
  - rooms
  - OSINT
  - IMINT
  - GEOINT
  - geolocation
  - reverse image search
  - Google dorking
  - image intelligence

draft: false
description: "Searchlight IMINT TryHackMe walkthrough: geolocate nine images and a video with reverse image search and Google dorking, from Carnaby Street to Singapore."
---

| <script src="https://tryhackme.com/badge/434937"></script>| <a class="twitter-follow-button" href="https://twitter.com/anir0y" data-size="large"> Follow @anir0y<a>|
|---|---|
|Searchlight - IMINT |![Searchlight IMINT room icon](https://cdn-images.tryhackme.com/room-icons/cbd741886fe1f0902d60525c81378eab.png)|

Searchlight - IMINT is an easy, beginner friendly OSINT room by zewen that teaches Image Intelligence (IMINT) and geospatial intelligence (GEOINT). There is no machine to attack here and no AttackBox: every task hands you a photo (and, at the end, a video) and asks you to work out where it was taken and to answer context questions about the place. The flag format is `sl{your answer}`, lowercase, with the answer inside the braces. If you like the investigative side of security more than the exploit side, this pairs well with the forensics mindset in the [EXT Analysis writeup](/post/thm-room-extanalysis/).

Nine tasks, twenty-two answers. The method stays the same throughout: read the image with your eyes first, pull out one keyword or landmark, then reach for a tool (Google, reverse image search, a map, or frame extraction) only when the eyes run out.

**One practical note before the tasks.** The challenge images embedded in each task currently render as broken theme art (a stock logo, a Sherlock silhouette, an eyes illustration) because TryHackMe's old image mirror returns Access Denied. The real photos are the per task attachments behind the **Download Task Files** button. Grab those first, or you will be geolocating a stock photo of two eyeballs.

## Task 1: the flag format

The welcome task just checks you read the brief. The text spells it out: the answer is **`sl{ready}`**. No capitalization needed, answer inside the braces.

## Task 2: your first challenge, use your eyes

The whole lesson of this task is that you do not always need a tool. The photo is a busy shopping street with an arch over it.

![A pedestrian shopping street in London with an arch reading WELCOME TO CARNABY STREET and shopfronts marked ON CARNABY STREET](/img/thm-searchlight/01-carnaby.jpg)

The arch reads "WELCOME TO CARNABY STREET" and the shop signs repeat "ON CARNABY STREET". No searching required. The street is **`sl{Carnaby Street}`**.

## Task 3: just Google it

A staircase descends into a London Underground entrance, flanked by two ornate lamp posts and a huge wall of advertising screens.

![An Underground subway entrance with Piccadilly lights, the Regent Street quadrant building behind, and stairs signed Piccadilly Circus Station](/img/thm-searchlight/02-piccadilly.jpg)

The stair wall reads "...LY CIRCUS STA", the curved building behind is the Regent Street quadrant, and the Coca-Cola and Hyundai screens are the famous Piccadilly lights. So the city is **`sl{London}`** and the station is **`sl{Piccadilly Circus}`**. From there the context questions are a quick search: Piccadilly Circus station opened on 10 December 1906, so **`sl{1906}`**, and it serves the Bakerloo and Piccadilly lines with two platforms each, giving **`sl{4}`** platforms.

## Task 4: keep at it

An airport style food court, with a banner overhead.

![An airport food court with a banner reading YVR CONNECTS and the web address YVR.ca](/img/thm-searchlight/03-yvr.jpg)

The banner says "YVR CONNECTS" and "YVR.ca". YVR is the airport code for Vancouver International Airport, so the building is **`sl{Vancouver International Airport}`** in **`sl{Canada}`**. The context twist is the city: the airport is named after Vancouver but it physically sits on Sea Island in the neighbouring city of Richmond, British Columbia, so the city is **`sl{Richmond}`**. Reading the name instead of the location is the trap.

## Task 5: coffee and a light lunch

This task comes with two photos, a plate of brunch and the view out of the cafe window. The food does not geolocate, but the window does.

![The view from a cafe window looking across the street at a corner shop signed The Edinburgh Woollen Mill](/img/thm-searchlight/04-coffee.jpg)

Across the road is a branch of The Edinburgh Woollen Mill on a corner. A reverse image search of the window view lands it in **Blairgowrie, Scotland, on Allan Street**, so the city is **`sl{Blairgowrie}`** and the street is **`sl{Allan Street}`**. The cafe opposite that Edinburgh Woollen Mill is The Wee Coffee Shop at 1 Allan Street, a small family run place. From its own listings: the email is **sl{theweecoffeeshop@aol<wbr>.com}** and the owners' surname is **`sl{Cochrane}`**. The phone is where the answer mask earns its keep. The number is 07878 839128, but the mask wants a seven then six grouping, which only fits the international form, so the accepted answer is **`sl{+447878 839128}`**.

{{< ad >}}

## Task 6: reverse your thinking

A cramped, bustling deli packed with people at long communal tables under red neon.

![A crowded New York delicatessen with long communal tables, packed with customers, the classic Katz's Deli interior](/img/thm-searchlight/05-katz.jpg)

A reverse image search returns Katz's Delicatessen in New York City immediately. The question asks for the famous nickname, which is **`sl{Katz's Deli}`**. The follow up is the Bon Appetit editor who worked a 24 hour shift there: the video "Working 24 Hours Straight at New York's Most Iconic Deli" is from the magazine's "24 Hours In" series and stars restaurant editor **`sl{Andrew Knowlton}`**.

## Task 7: locate this sculpture

A strange chrome and black sculpture of a moose, with a motorcycle for a torso and antlers made of handlebars and exhaust, standing against a reflective green glass wall.

![A sculpture of a moose or reindeer built from motorcycle parts, standing outside a reflective green glass building in Oslo](/img/thm-searchlight/06-moose.jpg)

The Norwegian poem in the hint is about a reindeer whose nose glows like an ember in the cold, and reverse image search confirms this is the motorcycle reindeer at Tjuvholmen in Oslo, beside the Astrup Fearnley Museum. The sculpture, by Magne Furuholmen and Apparatjik, is **`sl{Rudolph the Chrome Nosed Reindeer}`**, which fits the five word mask exactly. The second question points you at the tourism site visitoslo, where the outdoor sculpture page credits this exact photo to **`sl{Kjersti Stensrud}`**.

## Task 8: and justice for all

A blindfolded statue holds a set of scales aloft, in front of a red brick building, carrying a small V watermark in the corner.

![A bronze blindfolded Lady Justice statue holding scales, in front of a red brick apartment building, photographed by The Verge](/img/thm-searchlight/07-justice.jpg)

The challenge title gives away the character: she is **`sl{Lady Justice}`**. The V watermark is The Verge, and a reverse image search ties the photo to the federal courthouse in Alexandria, Virginia, so the location is **`sl{Alexandria, Virginia}`**. The last question asks for the building opposite, a hotel whose quality is shown in stars. On Courthouse Square, directly across from the Albert V. Bryan courthouse, sits **`sl{The Westin Alexandria Old Town}`**, a five word name that matches the mask on the nose.

## Task 9: the view from my hotel room

The final task is a video, not a still. Download it and pull out frames with FFmpeg so you can study the skyline:

```
  ffmpeg -i hotel.mp4 -vf fps=1/3 frames/f_%03d.jpg
```

The frames are full of landmarks: the Singapore Flyer, Marina Bay Sands, the Mandarin Oriental, the Riverside Point building and Clarke Quay Central, all overlooking the white umbrella canopies of Clarke Quay and the Singapore River.

![A video frame showing the Singapore Flyer observation wheel and the Mandarin Oriental hotel, confirming the city as Singapore](/img/thm-searchlight/08-singapore.jpg)

![A video frame over Clarke Quay showing the Riverside Point building and the river, pinning the viewpoint to the hotel above Clarke Quay](/img/thm-searchlight/09-clarkequay.jpg)

The camera looks down on the Clarke Quay canopies from a tall tower right beside them. The hotel with that elevated view over Clarke Quay is **`sl{Novotel Singapore Clarke Quay}`**, whose four word name matches the mask.

## Two takeaways

- **The answer mask is a verification tool, not just a hint.** Several answers here only resolve once you treat the underscore pattern as a constraint. The coffee shop phone number is an ordinary UK mobile, but the seven then six grouping forces the international `+447878 839128` form. Rudolph the Chrome Nosed Reindeer, The Westin Alexandria Old Town and Vancouver International Airport all confirm themselves because the word lengths line up exactly. When a candidate answer does not fit the mask, it is usually the answer that is wrong, not the room.
- **Read before you reverse.** The room is built to teach the order of operations: eyes, then keyword, then tool. Carnaby Street and YVR are solved by reading the image, not by a search engine. Reverse image search and FFmpeg are there for when the picture has no text to read, and even then the real work is the context questions you answer once you know the place.

Honourable mention to the degraded images: half the fun of this run was realising the inline challenge photos were dead and that the real evidence sat behind the Download Task Files button. On an OSINT room, the first thing to geolocate is sometimes the dataset itself.

Room solved 100%: 9 tasks, 22 answers.
