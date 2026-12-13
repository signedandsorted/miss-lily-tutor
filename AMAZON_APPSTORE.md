# Miss Lily Tutor on the Amazon Appstore (Yasmine's tablet)

Two ways to submit; both end with the same app on Fire tablets.

## Option A (recommended): hosted web app by URL
The app is already live at https://miss-lily-tutor.onrender.com and now asks
for the child's name on every launch (name gate), so it works for any kid.
1. Sign in at https://developer.amazon.com (Appstore developer console).
2. Add a new app -> type "Web App" (HTML5 web app).
3. Web App URL: https://miss-lily-tutor.onrender.com
4. Orientation: any; enable fullscreen. Recommended tablet devices: Fire 7 /
   Fire HD 8 / Fire HD 10 (and any Android tablet via Amazon Appstore).
5. Fill the listing (screenshots, description, age rating 5 and under /
   6-8). The final "Submit for review" button is Josh's click.
6. Amazon runs a web-app review; approval usually takes a few days.

## Option B: packaged web app (works offline)
1. Run scripts/build_amazon_zip.sh -> amazon/miss-lily-tutor-webapp.zip.
2. In the console, upload the zip instead of a URL.
3. Same listing and review steps as Option A.

## The name gate (both options)
Every launch shows "What's your name?" with a big kid-friendly box. The
grown-up types the child's name; Miss Lily then greets the child by name
(voice + banner) and the title becomes "<name>'s Math Tutor". The last
name used is pre-filled, and the name is sanitized (letters only, max 20).
No account, no data sent anywhere: the name lives only in the tablet's
localStorage.

## Before submitting (Josh only)
- Test on Yasmine's tablet: open the live site, type her name, confirm the
  greeting says her name and everything works.
- The final Submit button in the Amazon console is always Josh's.
