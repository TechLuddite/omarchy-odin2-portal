# C010: Resolve Docker firewall kernel prerequisites before recommending a patch

Target: [ROCKNIX/distribution](https://github.com/ROCKNIX/distribution).
Status: `research_only`. Priority: 3. Initial evidence October 13, reviewed
October 15, 2026. Not submitted.

## Problem

The ROCKNIX V3 kernel used on the Portal lacks `NFT_COMPAT` and legacy xtables,
so normal Docker bridge startup fails. The native nftables helpers `NFT_CT` and
`NFT_FIB_IPV4`/`NFT_FIB_IPV6` are also absent. NAT/conntrack core support alone
does not give a working bridge network.

## Proposed change

Find the minimal supported kernel configuration or dependency change and test
normal bridge networking before proposing it to the kernel owner. Do not propose
disabling the firewall globally as the fix.

## Evidence

ARM hello-world, Alpine and Compose passed only in a temporary daemon with
networking set to none. [Docker's native nftables documentation](https://docs.docker.com/engine/network/firewall-nftables/)
marks that backend experimental and describes forwarding and rule migration
needs. No backend switch, rule change or daemon enablement was made. Upstream
`next` was `68bff3f07a3bdc1f04c7bec327986fcc841ea712`. See the
[upstream review record](upstream-review.json) and the [backlog](../backlog.md).

## Before submission

- No tested kernel change exists yet.
- After a reviewed kernel candidate, test bridge, DNS, port publishing and
  desktop database workflows.
- Keep the failing default daemon disabled. Isolated containers without
  networking are not bridge acceptance.

## Credits

Docker/Moby, Linux netfilter and ROCKNIX contributors. See
[source pins](../../sources.json) and [credits](../../CREDITS.md).
