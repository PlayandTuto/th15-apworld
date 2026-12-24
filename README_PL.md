# Touhou 15 w Archipelago

[English version](README.md)

Nieoficjalny świat i klient [Archipelago](https://archipelago.gg) do gry
**Touhou Kanjuden ~ Legacy of Lunatic Kingdom** (Touhou 15).

> **Beta.** Sprawdzone w prawdziwej grze: odblokowania, startowe zasoby, etapy od 1 do 4, dotarcie do Hecatii,
> multiplayer i DeathLink. Ukończenie etapów 5, 6 i Extra Stage było testowane tylko w emulatorze.
> [Zgłoś](../../issues), co działa, a co nie.

## Co jest losowane

Grasz w **Practice Start**, a po znalezieniu odpowiedniego itemu także w **Extra Start**.

| Itemy | Checki |
|---|---|
| Postacie, etapy, Extra Stage | Dotarcie do bossa każdego etapu każdą postacią |
| Startowe życia, bomby i power | Ukończenie każdego etapu każdą postacią |
| Dodatkowe życie, bomba, pełny power (w trakcie gry) | To samo dla Extra Stage |

Razem to 48 checków, a z Extra Stage 56. Celem jest etap 6, Extra Stage albo oba, od 1 do 4 postaciami.

## Instalacja

Potrzebujesz Windowsa, [Archipelago](https://github.com/ArchipelagoMW/Archipelago/releases) 0.6.4 lub nowszego
i własnej kopii Touhou 15 **v1.00b**. Gra nie jest dołączona.

1. Pobierz `th15.apworld` i `Touhou15.yaml` z [Releases](../../releases).
2. Kliknij dwa razy `th15.apworld` i uruchom ponownie Archipelago Launcher.
3. Ustaw YAML po swojemu (co najmniej `name`), wrzuć go do folderu `Players` i kliknij **Generate**.
4. Wrzuć zip z folderu `output` na [archipelago.gg/uploads](https://archipelago.gg/uploads) i stwórz pokój.
5. Włącz grę, otwórz **Touhou 15 Client** w launcherze i połącz się z pokojem.

## Komendy klienta

| Komenda | Co robi |
|---|---|
| `/unlocks` | Pokazuje postacie, etapy i startowe zasoby |
| `/goal` | Pokazuje cel i postęp |
| `/deathlink on`, `/deathlink off` | Włącza i wyłącza DeathLink |
| `/deathlink_amnesty 3` | Wysyła tylko co trzecią Twoją śmierć |

## Twój zapis

Podczas gry klient zmienia odblokowania w pamięci gry, a przy zamykaniu przywraca Twoje własne.
**Najpierw zamknij klienta, potem grę.** Jeśli gra zamknęła się pierwsza: włącz ją ponownie, połącz się,
zamknij klienta, a potem grę.

Przed zmianami klient robi też kopię zapisu:
`%APPDATA%\ShanghaiAlice\th15\scoreth15.dat.ap-<data>.bak`.

## Znane ograniczenia

- Postęp celu jest zapisany na Twoim komputerze, więc kończ grę na tym samym, na którym ją zacząłeś.
- Tryb Pointdevice i zwykła gra nie wysyłają checków.
- Życia, bomby i power dostane w trakcie gry mogą pojawić się na ekranie dopiero po następnej zmianie.
- Jeśli inne narzędzie zmienia te same miejsca w kodzie gry, klient to wykryje i nie wystartuje.

## Budowanie

`python build.py` tworzy `th15.apworld`.

## Podziękowania

- [thprac](https://github.com/touhouworldcup/thprac) (MIT) za opisanie wielu adresów w pamięci gry
- [Nepley](https://github.com/Nepley) za światy do Touhou 6, 7, 8 i 10, które były inspiracją dla rozgrywki i opcji DeathLinka.
  Żaden kod nie został z nich skopiowany
- Zespół [Archipelago](https://github.com/ArchipelagoMW/Archipelago)

Touhou Project należy do Team Shanghai Alice (ZUN). To projekt fanowski, niezwiązany z autorem gry.
Kod jest na [licencji MIT](LICENSE).
