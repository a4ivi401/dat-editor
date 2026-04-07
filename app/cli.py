"""
Command-line interface for viewing and editing geosite.dat / geoip.dat.
Reuses the same storage/parser stack as the GUI.
"""
from __future__ import annotations

import argparse
import sys

from .models import Attribute, CIDR, Domain, GeoIP, GeoIPList, GeoSite, GeoSiteList
from .storage import FileType, infer_type, load, save


def register_cli(sub: argparse._SubParsersAction) -> None:
    """
    Attach CLI subcommands to a parent ArgumentParser subparsers object.
    """
    data = sub.add_parser("cli", help="CLI режим: управление категориями")
    data.add_argument("file", help="Путь к .dat файлу")
    data.add_argument("--type", choices=["geosite", "geoip"], help="Принудительный тип файла")
    data_sub = data.add_subparsers(dest="action", required=True)

    sp = data_sub.add_parser("list", help="Показать категории")
    sp.set_defaults(func=_cmd_list)

    sp = data_sub.add_parser("show", help="Показать содержимое категории")
    sp.add_argument("code")
    sp.set_defaults(func=_cmd_show)

    sp = data_sub.add_parser("add-domain", help="Добавить домен (geosite)")
    sp.add_argument("code")
    sp.add_argument("value")
    sp.add_argument("--domain-type", choices=["plain", "regex", "root", "full"], default="plain")
    sp.add_argument("--attr", action="append", default=[], help="ads, flag=true, weight=10")
    sp.add_argument("-o", "--output")
    sp.set_defaults(func=_cmd_add_domain)

    sp = data_sub.add_parser("remove-domain", help="Удалить домен (geosite)")
    sp.add_argument("code")
    sp.add_argument("value")
    sp.add_argument("-o", "--output")
    sp.set_defaults(func=_cmd_remove_domain)

    sp = data_sub.add_parser("add-cidr", help="Добавить CIDR (geoip)")
    sp.add_argument("code")
    sp.add_argument("cidr")
    sp.add_argument("-o", "--output")
    sp.set_defaults(func=_cmd_add_cidr)

    sp = data_sub.add_parser("remove-cidr", help="Удалить CIDR (geoip)")
    sp.add_argument("code")
    sp.add_argument("cidr")
    sp.add_argument("-o", "--output")
    sp.set_defaults(func=_cmd_remove_cidr)


# Helpers
def _parse_attr(text: str) -> Attribute:
    if "=" not in text:
        return Attribute(key=text, bool_value=True)
    key, raw = text.split("=", 1)
    if raw.lower() in {"true", "false"}:
        return Attribute(key=key, bool_value=raw.lower() == "true")
    try:
        return Attribute(key=key, int_value=int(raw))
    except ValueError:
        return Attribute(key=key, bool_value=True)


def _find_site(gs: GeoSiteList, code: str) -> GeoSite | None:
    for entry in gs.entries:
        if entry.code.lower() == code.lower():
            return entry
    return None


def _find_ip(gi: GeoIPList, code: str) -> GeoIP | None:
    for entry in gi.entries:
        if entry.code.lower() == code.lower():
            return entry
    return None


# Commands
def _cmd_list(args) -> None:
    ftype = infer_type(args.file, args.type)  # type: ignore[arg-type]
    _, data = load(args.file, ftype)
    if ftype == "geosite":
        for e in data.entries:  # type: ignore[union-attr]
            print(f"{e.code or e.country_code}\t{len(e.domains)} domains")
    else:
        for e in data.entries:  # type: ignore[union-attr]
            print(f"{e.code or e.country_code}\t{len(e.cidrs)} CIDRs")


def _cmd_show(args) -> None:
    ftype = infer_type(args.file, args.type)  # type: ignore[arg-type]
    _, data = load(args.file, ftype)
    if ftype == "geosite":
        e = _find_site(data, args.code)  # type: ignore[arg-type]
        if not e:
            sys.exit(f"Category {args.code} not found")
        print(f"geosite:{e.code} ({len(e.domains)} domains)")
        for d in e.domains:
            print("- " + d.render())
    else:
        e = _find_ip(data, args.code)  # type: ignore[arg-type]
        if not e:
            sys.exit(f"Category {args.code} not found")
        print(f"geoip:{e.code} ({len(e.cidrs)} CIDRs)")
        for c in e.cidrs:
            print(f"- {c.to_string()}")


def _cmd_add_domain(args) -> None:
    ftype = infer_type(args.file, args.type)  # type: ignore[arg-type]
    if ftype != "geosite":
        sys.exit("add-domain применим только к geosite")
    _, data = load(args.file, ftype)
    site = _find_site(data, args.code)  # type: ignore[arg-type]
    if not site:
        site = GeoSite(code=args.code)
        data.entries.append(site)  # type: ignore[union-attr]
    attrs = [_parse_attr(a) for a in args.attr]
    site.domains.append(Domain(value=args.value, dtype=args.domain_type, attributes=attrs))
    save(args.output or args.file, data, ftype)
    print(f"Added domain to {args.code}")


def _cmd_remove_domain(args) -> None:
    ftype = infer_type(args.file, args.type)  # type: ignore[arg-type]
    if ftype != "geosite":
        sys.exit("remove-domain применим только к geosite")
    _, data = load(args.file, ftype)
    site = _find_site(data, args.code)  # type: ignore[arg-type]
    if not site:
        sys.exit(f"Category {args.code} not found")
    before = len(site.domains)
    site.domains = [d for d in site.domains if d.value != args.value]
    save(args.output or args.file, data, ftype)
    print(f"Removed {before - len(site.domains)} entries")


def _cmd_add_cidr(args) -> None:
    ftype = infer_type(args.file, args.type)  # type: ignore[arg-type]
    if ftype != "geoip":
        sys.exit("add-cidr применим только к geoip")
    _, data = load(args.file, ftype)
    entry = _find_ip(data, args.code)  # type: ignore[arg-type]
    if not entry:
        entry = GeoIP(code=args.code)
        data.entries.append(entry)  # type: ignore[union-attr]
    entry.cidrs.append(_cidr_from_text(args.cidr))
    save(args.output or args.file, data, ftype)
    print(f"Added CIDR to {args.code}")


def _cmd_remove_cidr(args) -> None:
    ftype = infer_type(args.file, args.type)  # type: ignore[arg-type]
    if ftype != "geoip":
        sys.exit("remove-cidr применим только к geoip")
    _, data = load(args.file, ftype)
    entry = _find_ip(data, args.code)  # type: ignore[arg-type]
    if not entry:
        sys.exit(f"Category {args.code} not found")
    before = len(entry.cidrs)
    entry.cidrs = [c for c in entry.cidrs if c.to_string() != args.cidr]
    save(args.output or args.file, data, ftype)
    print(f"Removed {before - len(entry.cidrs)} entries")


def _cidr_from_text(text: str) -> CIDR:
    import ipaddress

    net = ipaddress.ip_network(text, strict=False)
    return CIDR(ip=net.network_address.packed, prefix=net.prefixlen)
