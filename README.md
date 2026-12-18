# Cloudflare Workers deployment

For analytics.ashoksdialect.workers.dev connect the analytics Worker to main. In Settings > Build use the repository root, leave the build command empty and use npx wrangler deploy as the deploy command. Wrangler reads wrangler.json, runs python3 pages.py and uploads only dist. Remove any previous --assets argument. Do not configure the same build twice.

After deployment check /data/ and /tables/catalog.js. The latter must start with const catalog=. A missing catalog leaves the viewer empty.

# NIFTY data on Cloudflare Pages

Connect a Git repository containing this directory and all CSV folders to Cloudflare Pages. Select the production branch you will push to.

| Pages setting | Value |
| --- | --- |
| Root directory | The directory containing pages.py, relative to the repository root. Leave blank if already at the root. |
| Framework preset | None |
| Build command | python pages.py |
| Build output directory | dist |

Use the current Pages build image. No pip packages, npm packages, environment variables, database or running server are required. Only publish dist. All table values are downloadable by site visitors.

Commit and push new CSVs to the production branch to update the live site. Local changes alone stay on your computer. Refresh the site after deployment. Each cloud build reads every CSV once in filename order within each folder. Use sortable filenames if order matters. Files must be UTF-8 with a header containing unique, nonblank names. Overlapping rows are retained.

For local use, Open Nifty.cmd watches files on Windows with Python installed. It appends additions in discovery order. To preview a clean cloud build, run python pages.py and open dist/index.html. The dist directory is replaced on each build. Keep source data outside dist and tables.

See [Pages build environment](https://developers.cloudflare.com/pages/configuration/build-image/) and [Pages limits](https://developers.cloudflare.com/pages/platform/limits/).

## Reading the hosted site in ChatGPT

Share the public /data/ URL with a web-enabled chat. The HTML directory links to static pages containing CSV text, column names and row counts. No browser scripting is needed. Include reader.py in Git.

- Options for a trading day use /data/options/YYYY-MM-DD/
- Yearly records use /data/vix/YYYY/, /data/yield/YYYY/ or /data/nifty_50_index/historical/YYYY/
- Other NIFTY 50 folders follow the historical URL pattern.

For example, ask ChatGPT to read a specific daily URL and filter by expiry, strike and option type. Ask it to report any truncation before calculating totals. Long pages may exceed web reader limits. For exhaustive analysis use the source CSVs directly.

These pages are public. A login or Cloudflare challenge can prevent ChatGPT from accessing them. The directory is generated only by pages.py and uses site-root links.

## Adding columns

Commit columns.json with the project. It preserves the original column order. Simply include new named columns anywhere in an incoming CSV. The build appends new names after the existing columns for that folder and fills missing cells with blanks. No edits to columns.json are needed. For fixed ordering across fresh deployments, you can also append new names to the relevant list there.

Names are case-sensitive after trimming and collapsing whitespace. A renamed field becomes a separate column. Keep the Date spelling for date navigation. Every row must have the same number of fields as its own file header.
