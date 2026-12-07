locals {
  domain = "makilele.com"
}

data "cloudflare_zone" "main" {
  filter = {
    name = local.domain
  }
}

import {
  to = cloudflare_zone.main
  id = data.cloudflare_zone.main.id
}

resource "cloudflare_zone" "main" {
  account = {
    id = data.cloudflare_zone.main.account.id
  }
  name = local.domain

  lifecycle {
    prevent_destroy = true
  }
}

resource "cloudflare_dns_record" "lab" {
  zone_id = cloudflare_zone.main.id
  name    = "*.lab.${local.domain}"
  type    = "A"
  content = "192.168.1.10"
  proxied = false
  ttl     = 1
}

resource "cloudflare_dns_record" "null_mx" {
  zone_id  = cloudflare_zone.main.id
  name     = local.domain
  type     = "MX"
  content  = "."
  priority = 0
  ttl      = 1
}

resource "cloudflare_dns_record" "spf" {
  zone_id = cloudflare_zone.main.id
  name    = local.domain
  type    = "TXT"
  content = "\"v=spf1 -all\""
  ttl     = 1
}

resource "cloudflare_dns_record" "dmarc" {
  zone_id = cloudflare_zone.main.id
  name    = "_dmarc.${local.domain}"
  type    = "TXT"
  content = "\"v=DMARC1; p=reject; sp=reject; adkim=s; aspf=s\""
  ttl     = 1
}
