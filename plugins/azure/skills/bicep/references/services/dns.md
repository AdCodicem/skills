# Azure DNS

Checked on 2026-12-12.

## Bicep

- Zone: `Microsoft.Network/dnsZones@2018-05-01` (or AVM
  `avm/res/network/dns-zone`, 0.6.2). Its name servers are a read-only output,
  `properties.nameServers`: four hosts `ns1-XX.azure-dns.com`,
  `ns2-XX.azure-dns.net`, `ns3-XX.azure-dns.org`, `ns4-XX.azure-dns.info`,
  where `XX` differs per zone. **Recreating a zone changes them**, which breaks
  the delegation: protect the zone with a lock.
- Records are child resources (`dnsZones/A|AAAA|CNAME|TXT|MX|SRV|CAA|NS`),
  each with `TTL` and its typed array (`TXTRecords: [{ value: ['...'] }]`,
  `MXRecords: [{ preference, exchange }]`, `SRVRecords: [{ priority, weight,
  port, target }]`, `CNAMERecord: { cname }`). The apex is `@`.
- **Alias records** (A, AAAA, CNAME only) point at an Azure resource with
  `targetResource: { id }`: a static web app, Front Door, Traffic Manager, CDN,
  or another record set of the zone. That is how an apex reaches a static web
  app.
- One record set per name and type: two TXT values at `@` (SPF and a
  validation token) go in one `TXTRecords` array, or the second deployment
  overwrites the first.
- Pricing: 0.50 USD per zone per month (first 25), 0.40 USD per million
  queries; record sets free up to 10,000.

## Migrating a zone from another DNS host

1. **Inventory the current zone**, not only the records you know: MX, SPF,
   DKIM, DMARC, verification TXT, mail client hosts (`mail`, `imap`, `smtp`,
   `autodiscover`, `autoconfig`) and SRV (`_autodiscover._tcp`,
   `_imaps._tcp`, `_submission._tcp`). Export it from the old host's interface
   when possible; public DNS shows only the names you think of asking.
2. Create the Azure zone with all of them and compare answers:
   `dig @ns1-XX.azure-dns.com <name> <type>` against the old servers.
3. **DNSSEC**: if the domain is signed at the old host, disable it there
   first and wait until the DS record is gone from the parent
   (`dig DS <domain> @8.8.8.8` empty) plus the DS TTL (1 h for `.fr`, 30 min
   for `.dev` observed). Changing name servers while the old DS is published
   makes validating resolvers reject every answer: site and mail vanish.
   At OVH the name server change is refused while DNSSEC is on, and the
   removal is announced as up to 24 h.
4. **Delegate**: at the registrar, replace the name servers with the four
   Azure ones ("use my own DNS servers", never a mix with the old host's).
   Keep the old zone at the registrar if its interface needs it to accept a DS
   later.
5. Verify `dig NS <domain> @8.8.8.8` and `dig SOA <domain>` from several
   resolvers; propagation is usually 1 h to a few hours, up to 48 h.
6. Only then bind custom domains ([static web apps](static-web-apps.md#custom-domains)).

## Delegation

- Use all four name servers (the SLA requires it); vanity name servers are not
  supported; the apex NS record set cannot drop Azure's servers
  ([delegate](https://learn.microsoft.com/azure/dns/dns-delegate-domain-azure-dns)).

## DNSSEC on Azure DNS

- Generally available since 2025-02-03. Bicep:
  `Microsoft.Network/dnszones/dnssecConfigs@2023-07-01-preview`, name
  `default` (the only API version is a preview); CLI
  `az network dns dnssec-config create`
  ([how-to](https://learn.microsoft.com/azure/dns/dnssec-how-to)).
- After signing, read the DS to give the registrar:
  `az network dns zone show -g <rg> -n <zone> --query "signingKeys[].delegationSignerInfo"`
  (algorithm 13, digest type 2). Azure rolls the zone-signing key itself.
- Sign only once the delegation to Azure is complete, then publish the DS.
  To unsign later: remove the DS at the registrar, wait its TTL, then unsign
  ([unsign](https://learn.microsoft.com/azure/dns/dnssec-unsign)).
- No separate DNSSEC charge appears on the pricing page (not stated either way).

## Protection

- A `CanNotDelete` lock on each zone: records can still be added and changed,
  the zone cannot be deleted. Removing a record needs the lock lifted.
- Creating a lock needs `Microsoft.Authorization/locks/*` (Owner, User Access
  Administrator), not Contributor: create it once with the owner's account,
  outside the site's stack
  ([locks](https://learn.microsoft.com/azure/azure-resource-manager/management/lock-resources)):

  ```bash
  az lock create -n protect-dns -t CanNotDelete -g <rg> \
    --resource-type Microsoft.Network/dnszones --resource <zone>
  ```
