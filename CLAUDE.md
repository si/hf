# Repo notes for Claude

## Show notes workflow (House Finesse episodes)

- Episode posts live at `src/posts/<year>/<date>-hf<num>-with-<dj>.md`. Follow the front matter and section conventions of the most recent existing post for the same DJ/format.
- Include a one-line `description` front matter field on every post — it renders as the subtitle under the episode title (see `src/_layouts/post.njk`).
- Track listings are always formatted `Artist(s) - Track Title (Remix)`: artist names first, then the title, with any remix/mix info in brackets at the end.
- Taylan's sets blend house with garage (skippy, swung rhythms), distinct from the disco-leaning club house the rest of the crew typically play — good background for his intros, but don't call out the contrast with other residents in the copy itself.
- Cover art (`coverImage` front matter, e.g. `HFxxx_with_DJName.jpeg`) usually can't be added directly — artwork typically arrives as a pasted image in chat, not a file on disk. When that happens:
  - Push the post/branch and open the PR as normal, referencing the expected image filename in front matter. Default the extension to `.jpeg` — files exported/uploaded from Canva land as `.jpeg`, not `.jpg`, and Si can't rename the extension on upload.
  - Give Si a direct link to the GitHub "Upload files" web view for that branch/path, so he can drop the image in himself, e.g.:
    `https://github.com/si/hf/upload/<branch-name>/src/img/cover-images`
  - Once he confirms the upload, pull the branch and check the actual filename committed — update `coverImage` in the post's front matter to match exactly, don't assume the extension.
- Until the House Finesse Live party on 12 Dec 2026 has happened, include this paragraph in every episode post, directly before the `vipBanner`: "You can join LYP, DJ Tai, One Phat DJ, Taylan and Disco77 at Salt & Cellar in Chelmsford on 12th December for the first ever House Finesse Live party. It's free to attend and we'll be taking over 7pm to 1am with endless soulful, disco and gospel tunes." (First used in HF350.)

### Finding cover art in Canva

- All of a season's episode artwork lives in one Canva file named `HF<season> Artwork` (e.g. "HF26 Artwork") — not a separate file per episode. Find it with `search-designs` (query the season number, e.g. "HF26").
- Each week's episode is one page within that file, not a whole design. To find the right page for a given episode number:
  - Use `read-design` with `filter.fields: ["design_content"]` and narrow `filter.page_indices` (binary-search a few indices at a time — the full unfiltered dump is one giant blob without page boundaries, so it's unreliable for pinpointing a page).
  - Match on the episode number/date/DJ text baked into the page, e.g. `hf335`, `love sensation`, `335`.
- Once the page index is confirmed, export just that page: `export-design` with `format: {type: "jpg", pages: [<index>]}` — export as `jpg`, not `png`. Note the file Canva actually hands back (and what Si ends up uploading) is a `.jpeg`, so reference `coverImage: "....jpeg"` in front matter, not `.jpg`. The returned download URL is short-lived (single-digit hours) — get it to Si (or download it) promptly.
- The export URL is served from `export-download.canva.com`, which this session's sandboxed network egress does not allow direct `curl`/`Bash` access to (403 from the proxy). Don't try to route around it — hand Si the URL directly, or use the Canva MCP tools only.

### Cover art compression and MP3 enclosure

- Once cover art is uploaded (see above), convert it to `.webp` for compression before committing — the raw Canva export is a ~3000x3000 `.jpeg` and can be 1MB+. Use `cwebp -q 85 -resize 1500 1500 "<uploaded file>" -o "<coverImage filename>.webp"` (matches the ~1500x1500 dimensions of other recent covers) and update `coverImage` in front matter to the `.webp` filename. `cwebp` isn't preinstalled — `apt-get install -y --no-install-recommends webp` if it's missing.
- Also make a smaller 1400x1400 JPG copy of the cover for the episode enclosure/Pinecast upload, saved alongside the webp as `src/img/cover-images/HF<num>_with_<DJ_Name>_1400.jpg` (e.g. `HF347_with_Sarah_Jae_1400.jpg`), under ~500KB (Apple Podcasts limit is 512KB). Resize with ImageMagick `convert <source> -resize 1400x1400 -quality 90 <out>` (drop quality until under 500KB); if `convert` is missing use `ffmpeg -i <source> -vf scale=1400:1400 -q:v 3 <out>`. It is not referenced in front matter; Si uploads it by hand.
- `scripts/check-enclosure.js <mp3-url>` reports file size and duration for a hosted episode MP3 and prints a ready-to-paste `enclosure:` front matter line. Requires `ffprobe` (`apt-get install -y --no-install-recommends ffmpeg` if missing).
- `pinecast.com` (where episode audio is hosted) is blocked by this session's sandboxed network egress, same as Canva's export-download host above — `curl`/`ffprobe`/the check-enclosure script all get a 403 from the proxy. Don't try to route around it. When the episode was uploaded from here (see "Uploading episodes to Pinecast" below) you already have the size/duration; otherwise ask Si for the file size (bytes) and duration, or have him run `node scripts/check-enclosure.js <url>` locally, then fill in `enclosure` yourself.
- `workers/enclosure-check/` is a deployed Cloudflare Worker (`hf-enclosure-check`, no MCP tool here can deploy/update it — only `wrangler deploy`, which Si runs) that does the same job from Cloudflare's edge, outside the sandbox network block: `GET https://hf-enclosure-check.<subdomain>.workers.dev/?url=<pinecast mp3 url>&format=text` returns ready-to-paste `enclosure`/`duration` front matter lines. Prefer pointing Si at this (or fetching it yourself if outbound access to `*.workers.dev` isn't blocked) over the ask-Si-to-run-a-script fallback above.

### Uploading episodes to Pinecast

The Pinecast MCP tools (`mcp__Pinecast__*`) can create the episode end to end from this session. First done for HF352.

1. **Get the MP3 into the session.** Files over ~30MB can't come through chat, and Claude can't reach Si's Mac/iCloud. Ask Si for a Google Drive share link set to **"Anyone with the link"** (a sign-in HTML page instead of audio means it isn't public). Download into its own scratchpad folder:
   `curl -sSL -o HF<num>.mp3 "https://drive.usercontent.google.com/download?id=<FILE_ID>&export=download&confirm=t"`
   then check it with `file` and `ffprobe -v error -show_entries format=duration,size -of default=nw=1 HF<num>.mp3` (gives `enclosure` bytes and `duration`). Needs `drive.google.com` and `drive.usercontent.google.com` on the environment's network allow list.
2. **Podcast slug** is `housefinesse` (`list_podcasts`).
3. **Upload artwork and audio.** Call `start_upload` with `podcast: "housefinesse"` and `type: "episode_art"` (the `_1400.jpg`, `image/jpeg`, max 2MB) or `type: "episode_audio"` (`audio/mpeg`). Save each result JSON to the scratchpad (never commit it: it holds temporary AWS credentials; the form expires after 6 hours) and send the file with `python3 -I scripts/pinecast-upload.py <result.json> <file>`. `204` means success. The upload URL is on `*.cloudfront.net`, which must be on the network allow list (Si added it). If Claude can't get the MP3, generate the form anyway and give Si a one-off shell script (in the scratchpad) that runs the same curl on his Mac.
4. **Match the existing episodes** before creating: `list_episodes` / `get_episode` on the previous show. Recent episodes publish Fridays at `05:00:00Z`, use `episode_type: "full"`, `explicit_override: "NONE"`, `flair: ["flair_transcript"]`, `private: false`, the post's `description` front matter as `subtitle`, and `season_number` / `episode_number` from the post's `season` / `episode`.
5. **`create_episode`** with the two handles (`audio`, `artwork`), `audio_duration` in seconds, `external_url` set to the post's page on the site, matching earlier episodes: `https://housefinesse.com/shows/<post filename without the date prefix>?utm_source=feed` (e.g. `https://housefinesse.com/shows/hf353-with-lyp?utm_source=feed`), and `publish` set to the release time. Confirm the publish time is in the future — a past/present time goes live immediately.
6. **Show notes (`description`)** are the post body in Markdown, with one change: Pinecast can't render the `{% vipBanner "..." %}` shortcode, so replace it (same position, before `## Track Listing`) with a plain link to the VIP Club Patreon:
   `**<banner message from the shortcode>** [Join the VIP Club for free](https://www.patreon.com/cw/HouseFinesseClub)`
   (that URL is where `/club` and `/vip` redirect, see `src/_redirects.liquid`). Never send the raw shortcode or drop the VIP line.
7. **Fill in the post** from the created episode's `id`:
   `enclosure: "https://pinecast.com/listen/<episode id>.mp3 <bytes> audio/mpeg"` and `duration: "HH:MM:SS"` from the ffprobe output. (Pinecast writes title/artwork tags into the MP3 afterwards, so the hosted size may drift by a few KB; the enclosure-check worker gives the exact figure once live.)
8. Edits after creation go through `update_episode` (it can't replace the audio). Delete the downloaded MP3 from the scratchpad when done, and tell Si he can make the Drive file private again.

## Scheduling posts on Buffer

New social posts can be scheduled straight from Claude using `tools/buffer.py`
(see `tools/README.md` for auth, channel IDs and flags). Always use the
`housefinesse` brand, and run `account` first to confirm the organisation is
House Finesse, not another brand's.

Whenever you draft social posts (episode promos or any other copy):

1. Show the draft copy in chat as usual.
2. Ask Si whether he wants each post **scheduled for a specific time** or
   **posted straight away**. Don't assume, and don't post before he answers
   and the final text is agreed.
3. Based on his answer, send it to Buffer:
   - specific time: `--due-at <ISO 8601 with UK offset>` (`+00:00` GMT,
     `+01:00` BST; clocks change last Sunday of March and October)
   - straight away: `--now`
   - if he just says "queue it", omit both and it goes on the Buffer queue
4. Run with `--dry-run` first if anything about the channel or time is unclear,
   then report back the post ID, channel and due time.

Say which channels aren't connected in Buffer rather than silently skipping them.

## Newsletter archive

- Past monthly newsletter drafts/copies live in `newsletters/` at the repo root (not under `src/`), so they're kept in git history but never built into the site.
- File per issue: `newsletters/<year>-<month>-<short-slug>.md`, with front matter for `month`, `sentDate`, `subject`, `previewText` and `status` (`draft`/`sent`).
- Genuine past sends (extracted from PDFs Si forwards) live under `newsletters/reference/` - treat these as the style guide for tone and section structure, closer to reality than anything invented from scratch.
- There are two separate email channels, easy to mix up - check the sender before treating something as "the newsletter":
  - **The general newsletter** goes out via **Beehiiv** (`housefinesse@mail.beehiiv.com`), to subscribers from the site's signup form. This is "the monthly newsletter" Si usually means, and the one that should push people towards joining the Patreon VIP Club. Structure (see `newsletters/reference/2026-03-28-beehiiv-three-mixes.md`): casual intro paragraph recapping the gap since the last send, a "What's been playing?" section with one subsection per episode (bold `HF### with DJ` heading, italicised one-line hook, a short blurb naming standout tracks, then a "Listen to [DJ] now" or similar link), then a VIP Club/Patreon plug, optionally an editorial/discussion segment or a bonus chart/extra, and a footer with `#HouseMusicAllDayLong`, preferences/unsubscribe link, and the beehiiv address block.
  - **Patreon Creator posts** (`housefinesseclub@creator.patreon.com`) are a distinct channel, auto-emailed only to Patreon followers/members - this *is* the VIP Club, not a place to be advertising it. See `newsletters/reference/2026-07-31-patreon-5-shows.md` for its style (same per-episode recap shape, but framed for people already inside the club - competitions, membership perks, "join the app" footer).
  - `src/pages/newsletter.md` still has an old Mailchimp signup embed on the live site - it's unclear whether that's stale or still wired up to anything; check with Si before assuming Mailchimp is in the loop at all.

## PR previews

- Cloudflare Pages auto-deploys a preview on every push to a PR and posts/updates a comment with the link — no need to construct these URLs manually, just read them off the latest bot comment on the PR.
  - Cloudflare Pages branch preview pattern: `https://claude-<branch-name-slug>.house-finesse.pages.dev` (also a per-deploy preview URL with a random hash, which changes every push — the branch preview URL is the stable one to hand to Si)
- If subscribed to PR activity, these bot comments arrive as webhook events on every push — routine "processing"/"build in progress" updates need no action; only act once a deploy fails or is needed for something (e.g. confirming a fix actually resolved a rendering issue).
