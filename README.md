# Home Network Lab

My home network, built and run as a hands-on lab while I move from software engineering into network and data center infrastructure. It's a segmented UniFi network with PoE cameras, wireless sensors, a NAS, and automation I wrote myself.

<!-- Replace anything in [brackets] with your own details, and delete this comment. -->

![Home network diagram](diagrams/home-network.png)

*Editable source: [`diagrams/home-network.drawio`](diagrams/home-network.drawio). Open it at [app.diagrams.net](https://app.diagrams.net).*

## Hardware

| Device | Model | Role |
|---|---|---|
| Gateway | UniFi Cloud Gateway Max | Routing, inter-VLAN firewall, DHCP per VLAN |
| Switch | UniFi USW Pro Max | Managed PoE switching, VLAN trunks |
| Access points | UniFi U7 Pro × 2 | Wi-Fi, each SSID mapped to a VLAN |
| Cameras | Unifi Bullet G6 | PoE security cameras (IoT VLAN) |
| Sensor hub | UniFi SuperLink Gateway (USL), PoE from the switch | Wireless link for the entry and motion sensors |
| Sensors | Unifi all-in-one sensors × 2 | Wireless entry and motion sensors |
| NAS | UGREEN idx6011 pro | File shares, backups, camera footage, automation host |

## VLAN plan

| VLAN | Name | Subnet | What lives here |
|---|---|---|---|
| 1 | Management | 192.168.1.0/24 | Gateway, switches, APs, controller |
| 10 | Home Trusted | 192.168.10.0/24 | Laptops, phones, NAS, scan-sorter script |
| 20 | IoT | 192.168.20.0/24 | Smart appliances, printer, smart home devices, security cameras |
| 30 | Guest | 192.168.30.0/24 | Guest Wi-Fi, client isolation, internet only |

## Firewall rules

| # | Source | Destination | Action | Why |
|---|---|---|---|---|
| 1 | Trusted | Any | Allow | My own devices can reach everything |
| 2 | Printer (IoT) | NAS, SMB 445 | Allow | Scans land on the NAS for the auto-filing script |
| 3 | IoT | Trusted, Management | Block | Untrusted devices can't reach my computers or network gear; IoT clients are also isolated from each other |
| 4 | Guest | All local networks | Block | Guests get internet only |
| 5 | Any except Trusted | Management | Block | Only my devices can manage the network |

Return traffic (established/related) is allowed so replies get back.

## Projects

### Scan-to-NAS auto-filing
When I scan a document on the network printer, it lands on the NAS, and a script reads the title and files it into the right folder automatically.
- **How it works:** a Python script (standard library only) watches the scan inbox, matches keywords in each filename against `rules.json`, and moves the file into `Folder/Year/`. Duplicates are never overwritten, and anything unmatched goes to `Unsorted/`.
- **Runs on:** [the NAS via Docker / cron / Task Scheduler]
- **Code:** [`scripts/scan-sorter/`](scripts/scan-sorter/)

### [Next project]
[One paragraph: what problem it solves, how it works, what you learned.]

## Troubleshooting log
Real problems I hit and how I fixed them. This is the part interviewers ask about.

| Problem | Cause | Fix |
|---|---|---|
| Casting to the smart TV stopped working after I moved it to the IoT VLAN. | My phone and computer are on the trusted home VLAN, so once the TV moved to the IoT VLAN, the firewall blocked traffic between them. | In UniFi, I enabled mDNS so devices on the trusted VLAN can discover the TV. I also added a firewall rule allowing the trusted VLAN to reach the TV on the casting ports (TCP 8008–8009 and 8443). |

## Roadmap
- [ ] CCNA (studying now)
- [ ] Cisco switch lab: VLANs, trunks and spanning tree on the CLI
- [ ] Monitoring: Prometheus + Grafana on the NAS
- [ ] Nightly config backups to Git with change alerts
- [ ] NetBox inventory filled in from the UniFi API

## Skills shown
VLAN design · inter-VLAN firewalling · PoE planning · wireless (SSID-to-VLAN mapping) · NAS storage and permissions · Python automation · documentation
