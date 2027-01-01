"""connection.md: instructions to keep with a pairing file.

It holds nothing the pairing file doesn't already show: names, the address and
when it expires. It is written in the main site's language, Swedish or English.
"""

from __future__ import annotations

from datetime import datetime

SV = """# Anslut till {main}

Den här mappen ska innehålla parkopplingsfilen **{file}** från Remote Site Monitor. Med den kan en fjärrplats ansluta till **{main}** utan att någon behöver vara där.

| | |
|---|---|
| Huvudplats | {main} |
| Adress | {url} |
| Fungerar till | {expires}, en gång |
| Kod från | {approver}s autentiseringsapp |

## Innan du börjar

- Fjärrplatsen behöver internet och måste nå {url}.
- Du behöver en webbläsare ansluten till fjärrplatsens Home Assistant, till exempel en bärbar dator på platsens eget nätverk.
- Filen laddas upp från den enhet vars webbläsare du använder. USB-minnet sätts alltså i datorn, inte i Home Assistant-lådan. På en telefon kan filväljaren oftast ta filen direkt från OneDrive.
- Se till att {approver} kan läsa upp en kod från sin autentiseringsapp, till exempel i telefon. Koden byts var 30:e sekund.

## Gör så här på fjärrplatsen

1. Installera **Remote Site Monitor** (via HACS) och starta om Home Assistant.
2. Gå till **Inställningar > Enheter och tjänster > Lägg till integration > Remote Site Monitor**.
3. Välj **Fjärrplats: importera en parkopplingsfil**.
4. Fyll i:
   - **Parkopplingsfil:** {file}
   - **Namn på den här platsen:** till exempel *Stugan*
   - **Kod från autentiseringsappen:** en **ny** kod från {approver}s app, inte den som användes när filen skapades.
5. Välj vad {main} får se och styra, och tryck **Bekräfta**.

Nu visas platsen på {main}, och den ansluter av sig själv igen efter avbrott.

## Om något går fel

- **Fel kod:** filen behålls. Ange nästa kod. Efter fem felaktiga koder fungerar filen inte längre.
- **Filen är använd eller har gått ut:** be om en ny fil från {main}.
- **Huvudplatsen svarar inte:** kontrollera att fjärrplatsen har internet och att {url} går att nå. Huvudplatsens klocka måste också gå rätt.
- **Filen har kommit bort:** på {main} väljer du *Huvudplats: dra tillbaka oanvända parkopplingsfiler*.

## Är det här säkert?

Filen innehåller inga lösenord, nycklar eller token, bara det som står i tabellen ovan. Den fungerar inte utan en kod från {approver}s app, bara en gång, och bara till {expires}. Radera gärna filen och den här instruktionen när platsen är ansluten.

Lita inte på Remote Site Monitor för larm, värme eller frostskydd.
"""

EN = """# Connect to {main}

This folder should hold the pairing file **{file}** from Remote Site Monitor. With it, a remote site can connect to **{main}** without anyone being there.

| | |
|---|---|
| Main site | {main} |
| Address | {url} |
| Works until | {expires}, once |
| Code from | {approver}'s authenticator app |

## Before you start

- The remote site needs internet access and must reach {url}.
- You need a browser connected to the remote site's Home Assistant, for example a laptop on the site's own network.
- The file is uploaded from the device whose browser you use. So the USB stick goes in the laptop, not in the Home Assistant box. On a phone, the file picker can usually take the file straight from OneDrive.
- Make sure {approver} can read you a code from their authenticator app, for example over the phone. The code changes every 30 seconds.

## On the remote site

1. Install **Remote Site Monitor** (through HACS) and restart Home Assistant.
2. Go to **Settings > Devices & services > Add integration > Remote Site Monitor**.
3. Choose **Remote site: import a pairing file**.
4. Fill in:
   - **Pairing file:** {file}
   - **Name of this site:** for example *Cabin*
   - **Code from the authenticator app:** a **new** code from {approver}'s app, not the one used when the file was made.
5. Choose what {main} may see and control, and press **Submit**.

The site now shows on {main}, and connects again by itself after a break.

## If something goes wrong

- **Wrong code:** the file is kept. Enter the next code. After five wrong codes the file no longer works.
- **The file is used or has expired:** ask for a new file from {main}.
- **The main site doesn't answer:** check that the remote site has internet access and can reach {url}. The main site's clock must also be right.
- **The file is lost:** on {main}, choose *Main site: withdraw unused pairing files*.

## Is this safe?

The file holds no passwords, keys or tokens, only what the table above shows. It doesn't work without a code from {approver}'s app, works once, and only until {expires}. You can delete the file and these instructions once the site is connected.

Don't rely on Remote Site Monitor for alarms, heating or frost protection.
"""


def _clean(value: str) -> str:
    """Keep names from breaking the Markdown."""
    return " ".join(str(value).replace("|", "/").replace("`", "'").split())


def connection_guide(
    *, main: str, url: str, file: str, approver: str, expires: datetime, language: str
) -> str:
    """Return the instructions for one pairing file."""
    text = SV if language.lower().startswith("sv") else EN
    return text.format(
        main=_clean(main) or "Home",
        url=_clean(url),
        file=_clean(file),
        approver=_clean(approver),
        expires=expires.strftime("%Y-%m-%d %H:%M"),
    )
