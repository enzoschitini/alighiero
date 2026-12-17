# Provenance

Proof that the code existed in this form, under this author, at this date.

| Item | Value |
|------|-------|
| Release | `v0.1.0` (signed tag) |
| Commit | `f92991237ff28bb9732be8bb77d0e0cdfe49438d` |
| Archive SHA-256 | `ab516a7aab9be5158cdaf5aa93013e8c1130002c46e8992d6369d27701dd6890` |
| Timestamp proof | [alighiero-v0.1.0.tar.ots](alighiero-v0.1.0.tar.ots) (OpenTimestamps) |
| Author | Enzo Schitini, Apache-2.0 (see [NOTICE](../NOTICE)) |

## Verify

```
git archive --format=tar -o alighiero-v0.1.0.tar v0.1.0
sha256sum alighiero-v0.1.0.tar          # must match the hash above
ots upgrade alighiero-v0.1.0.tar.ots    # once, after Bitcoin confirms (a few hours)
ots verify alighiero-v0.1.0.tar.ots
```

The `.ots` file was created pending: it records the hash in public
calendar servers, which anchor it in a Bitcoin block. Run `ots upgrade`
once and commit the upgraded file to make the proof self-contained.
