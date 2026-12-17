# Provenance

Proof that the code existed in this form, under this author, at this date.
Author: Enzo Schitini, Apache-2.0 (see [NOTICE](../NOTICE)).

| Release | Commit | Archive SHA-256 | Timestamp proof |
|---------|--------|-----------------|-----------------|
| `v0.1.0` | `f92991237ff28bb9732be8bb77d0e0cdfe49438d` | `ab516a7aab9be5158cdaf5aa93013e8c1130002c46e8992d6369d27701dd6890` | [alighiero-v0.1.0.tar.ots](alighiero-v0.1.0.tar.ots) |
| `v0.1.1` | `1fea18cd` (see `git rev-parse v0.1.1^{commit}`) | `608f2591d42e6effdf2ae5bd75102649ca56617ac124ad360bbca9b91a9c058b` | [alighiero-v0.1.1.tar.ots](alighiero-v0.1.1.tar.ots) |

`v0.1.1` is the first release whose LICENSE names the copyright holder.
`v0.1.0` is kept as is, so its timestamp stays valid.

## Verify

```
git archive --format=tar -o alighiero-v0.1.1.tar v0.1.1
sha256sum alighiero-v0.1.1.tar          # must match the hash above
ots upgrade alighiero-v0.1.1.tar.ots    # once, after Bitcoin confirms (a few hours)
ots verify alighiero-v0.1.1.tar.ots
```

The `.ots` files were created pending: they record the hash in public
calendar servers, which anchor it in a Bitcoin block. Run `ots upgrade`
once and commit the upgraded files to make the proofs self-contained.
