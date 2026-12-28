# Collect the data

The repository already contains the collected data. Collect again to add the TASes published since, or to update the world records.

> [!IMPORTANT]
> Both sites restrict AI uses in their `robots.txt` (speedrun.com: `ai-train=no`). Ask for their agreement before a full collection.

## Try it on a few TASes

Give a URL or an email, so that the sites can reach you:

```sh
mise run collect --limit 10 --contact https://github.com/you/your-fork
```

The last line counts what happened to all the TASes in the file:

```
Outcomes: {'unknown_goal': 1426, 'accepted': 1315, ...}
```

[Data and model files](../reference/files.md#rejections) explains each outcome.

## Add the new TASes

```sh
mise run collect --contact https://github.com/you/your-fork
```

You can stop it with Ctrl+C and start it again: it skips the TASes already in the file.

On a Mac, keep it awake during a long collection:

```sh
caffeinate -is mise run collect --contact https://github.com/you/your-fork
```

## Update the world records

```sh
mise run collect --refresh --contact https://github.com/you/your-fork
```

This also reads again the records collected at least a week ago. With the whole file to refresh, expect 4 to 5 hours.

## Retry the rejected TASes

Do this after an improvement in the way games or leaderboards are found:

```sh
mise run collect --retry-rejected --contact https://github.com/you/your-fork
```

It keeps the accepted TASes as they are.

## Collect everything again

Do this when the accepted TASes may be wrong too. Move the file away first:

```sh
mv data/collected_tas.jsonl ~/collected_tas.backup.jsonl
mise run collect --contact https://github.com/you/your-fork
```

The responses of the last 7 days are in `.cache/collection`, so a second collection in the same week sends few requests. From an empty cache, expect a night or more.

## If it stops

- **`ServiceUnavailable`**: the site is struggling, or asks for a wait of more than an hour. Start again later.
- **`CollectionRefused`**: the site answered 401 or 403. Do not insist: contact its team.
