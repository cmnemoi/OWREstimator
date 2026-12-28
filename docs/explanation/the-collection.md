# Why the collection takes hours

## Not getting in the way

Volunteers run TASVideos, and players use speedrun.com all day. The script sends one request at a time: every 60 seconds on TASVideos, as its `robots.txt` asks, and every 10 seconds on speedrun.com.

speedrun.com documents a much higher limit, but it answered "too many requests" well before that during the first collections. Each time a site complains, the script halves its pace for the rest of the run. It also waits longer after each failure, by a random duration, and respects the delay the site asks for. A refusal stops everything.

It introduces itself as `OWREstimator-scraper`, with a contact if you give one, so that an administrator can identify it.

The script writes each TAS as soon as it is processed, and keeps the responses for 7 days. A crash at 4 a.m. costs one TAS. A longer cache would save requests, but it would bring back old records, and falling records are what the monitoring looks for.

## Finding the right leaderboard

A TAS and a leaderboard describe their rules in free text. Comparing a "warpless" TAS with an Any% record would teach the model something false, so the script only accepts a leaderboard whose words match the goal of the TAS. If two leaderboards could match, it gives up. A TAS rarely says on which difficulty it was made, for example, so a game with one leaderboard per difficulty is often lost. Runs on console and on emulator are ranked together, since a perfect run is as fast on both. When another platform, such as the Switch, has its own leaderboard, the script takes the one of the original console.

The name of the game needs the same care. The script accepts a different spelling when it is sure: `Pokémon Gold` for `Pokémon Gold/Silver`, or `Hagane` for `Hagane: The Final Conflict` if no other game of the same console could match. It does not drop the subtitle of a TAS, because that is often the name of a fan-made hack.

This rejects 7 TASes out of 10. I prefer 1023 examples I can trust to a larger set of doubtful ones.

## Three traps

**Glitches that end the game.** Some TASes jump to the credits in seconds, where players race under rules that ban it. Early versions predicted 0.2 seconds for Super Mario Bros. 3. These TASes are now left out of the training.

**Games with the same name.** Spider-Man 2 on DS is not the game of the GameCube, and a Flash game called Uncharted 2 has little to do with the PlayStation 3 one. The script compared them anyway, until I looked at the TASes much faster than their record. It now checks that speedrun.com lists the game on the platform of the TAS.

**Timing methods.** Some leaderboards use an in-game timer, and their best runs may have no real time at all. The script used to read real time everywhere: for Furi, it took a 33-minute run from 2017 for the record, which was 27 minutes. It now reads the timing of each leaderboard, and only learns from those in real time, like TASes. The app accepts them all, with a rougher estimate for the others.
