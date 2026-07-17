# Weekly Tuesday Tip → Discord

Posts a random past "Tuesday Tips" article from Ultiworld to a Discord channel,
automatically, once a week — for free, using GitHub Actions.

No bot hosting, no server, nothing to keep running on your own machine.

## How it works

- A Python script crawls Ultiworld's [Tuesday Tips archive](https://ultiworld.com/tag/tuesday-tips/)
  and caches every article it finds in `data/tuesday_tips.json`.
- Every Tuesday, GitHub Actions runs the script: it checks for any newly
  published tips, adds them to the cache, picks one article at random from
  the whole archive, and posts it to your Discord channel via a webhook.
- The cache is committed back to the repo automatically, so the (slow)
  full crawl only ever needs to happen once.

## Setup (about 10 minutes)

### 1. Create a Discord webhook

1. In Discord, go to the channel you want the tips posted in.
2. Click the gear icon (Edit Channel) → **Integrations** → **Webhooks** → **New Webhook**.
3. Give it a name/avatar if you like, then click **Copy Webhook URL**. Keep this handy.

### 2. Create a GitHub repository

1. Go to [github.com/new](https://github.com/new) and create a new repository
   (public or private, doesn't matter — e.g. `tuesday-tips-bot`).
2. Upload all the files from this folder into it, keeping the folder
   structure intact (`scripts/`, `.github/workflows/`, `data/`,
   `requirements.txt`, this `README.md`).
   - Easiest way: on the repo's GitHub page, use **Add file → Upload files**
     and drag the whole folder in, or use `git` locally if you're comfortable
     with it.

### 3. Add your webhook URL as a secret

1. In your new repo: **Settings → Secrets and variables → Actions → New repository secret**.
2. Name: `DISCORD_WEBHOOK_URL`
3. Value: paste the webhook URL you copied in step 1.
4. Save.

### 4. Run it once manually (to seed the archive)

1. Go to the **Actions** tab in your repo.
2. Click on the **Weekly Tuesday Tip** workflow.
3. Click **Run workflow** (this is the `workflow_dispatch` trigger).
4. The first run will take a minute or two — it's crawling the *entire*
   Tuesday Tips archive back to 2015. Check your Discord channel; you should
   see a random tip posted, and `data/tuesday_tips.json` will show up in the
   repo with every article it found.

That's it. From here on, it runs automatically every Tuesday at 08:00 UTC.

## Adjusting the schedule

Edit the `cron` line in `.github/workflows/weekly-tip.yml`. The format is
`minute hour day month day-of-week` (all in UTC). For example, to post
Monday evenings at 18:00 UTC instead:

```yaml
- cron: "0 18 * * 1"
```

[crontab.guru](https://crontab.guru) is a good tool for building these if
you want something more specific.

## Notes

- GitHub Actions' free tier includes 2,000 minutes/month for private repos
  (unlimited for public repos) — this job takes well under a minute per
  week, so cost isn't a concern.
- If Ultiworld ever changes their page layout and the scraper stops finding
  articles, the script will fail loudly in the Actions log rather than
  posting nothing silently.
