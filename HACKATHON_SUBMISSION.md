# Hackathon submission draft — ReliefMatch

Use these field values in the preliminary-round form. Confirm that the deployed Vercel build and demo accounts work before submitting.

## Project title

ReliefMatch

## Chosen domain

Partnerships for the Goals (SDG 17)

## Relevant UN target number

17.17

## Intended users

People and families affected by floods and other disasters need a clear way to report urgent needs. Community members and field volunteers submit and update requests. Verified NGOs review requests, list available supplies, and coordinate deliveries. Administrators verify organizations and requests and oversee platform activity.

## Problem statement and solution

During floods and other disasters, NGOs and local responders often work from separate information. This can send similar aid to the same location while nearby communities remain underserved. ReliefMatch brings community needs, NGO stock, volunteers, and delivery updates into one shared coordination platform. It records requests with location, urgency, requested quantity, and affected-person count; helps verified NGOs compare relevant stock with requests using an explainable score; and tracks accepted allocations and delivery status.

## Working features

- Role-based accounts for community members, volunteers, NGOs, and administrators.
- Create and review requests with category, quantity, urgency, affected-person count, district/upazila, and map-selected coordinates.
- Feed and request detail pages with status, comments, and interest/going activity.
- Map view for geolocated requests and eligible NGO stock.
- NGO stock records with quantity, location, and expiry date.
- Explainable category, quantity, distance/location, urgency, and expiry-based match suggestions; NGOs accept before stock is reserved.
- Volunteer task assignment and delivery progress tracking.
- Notifications, request history, and database-backed overview totals.
- Bengali/English assistant with optional Gemini intent extraction and local fallback.

## Known limitations and simulated features or data

- All records prefixed or described as DEMO are fictional sample data, including accounts, people affected, requests, locations, inventory, interests, comments, notifications, assignments, and delivery outcomes. They do not represent real emergencies or real organizations.
- Demo map coordinates are sample Bangladesh locations. OpenStreetMap supplies map tiles; it does not provide live disaster detection or rescue information.
- Matching is deterministic and explainable. AI does not allocate resources or verify a request. Gemini is optional and is used for intent extraction; local parsing is the fallback.
- The assistant and matching results depend on available database records. There is no live government/disaster feed, emergency dispatch, rescue guarantee, or continuous background monitoring.
- Notifications refresh by polling and can be delayed; they are not real-time push notifications.
- Users must not treat the demo as an emergency service.

## Live application URL

https://relifmatchfrontend.vercel.app

## Demo credentials — demo-only

Shared password: `DemoOnly-ReliefMatch-26!`

- Admin: `demo.admin@reliefmatch.test`
- Community user: `demo.member01@reliefmatch.test`
- Volunteer: `demo.volunteer01@reliefmatch.test`
- NGO: `demo.ngo.river@reliefmatch.test`

The same demo credentials are listed on the public `/docs` page. Confirm the deployed database has the seed records and test each login before submission.

## Demo video URL

PENDING — record a video under 3 minutes, upload it to YouTube or Google Drive with public playback enabled, then replace this line with the share URL.

Suggested 2:30 walkthrough: show the public landing page and demo disclaimer; sign in as a community user and open the request feed/map; show a need and affected-person count; sign in as an NGO and show stock plus a match; sign in as a volunteer and show task status; finish on the admin review and mention that all visible sample records are fictional.

## Public GitHub repository URL

https://github.com/samiul-seam/ReliefMatch-Hackathon-
