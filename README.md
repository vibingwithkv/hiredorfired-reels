# hiredorfired autopost

Posts reels to Instagram on a schedule from GitHub Actions, through Instagram's official API.
Add `reels/NNN-name.mp4` and `queue/NNN-name.json` (caption, `publish_at` with time zone,
`approved: true`). Every 30 minutes `post.yml` posts anything approved and due, then records
the permalink in the queue file, deletes the video, and rewrites the repo's history to one
commit so posted videos don't linger. Push a reel only when it's due to post. `refresh-token.yml` renews the Instagram token weekly.

Secrets: `IG_TOKEN` (long-lived Instagram token), `GH_SECRETS_PAT`
(fine-grained token for this repo only, Secrets: read and write). Pages: on, branch main, root.
