## Running the command

### How do I open PowerShell?

Right-click the Windows Start button and choose Terminal or Windows PowerShell. You can also open the Start menu, type "PowerShell" and press Enter.

Paste the command (right-click, or Ctrl+V) and press Enter. The command is long, so pasting may take a second or two.

### Do I need to change any PowerShell settings first?

No. A pasted command isn't a script file, so the execution policy doesn't apply: there's no need for `Set-ExecutionPolicy` or any other setting. Both Windows PowerShell 5.1, which comes with Windows, and PowerShell 7 run it.

### Do I need to run it as an administrator?

Usually not. Battle.net installs the game so that ordinary users can write to its folder.

If you see "Access denied", right-click the Start button, choose Terminal (Admin) or Windows PowerShell (Admin), and run the command again.

### Is there something easier than opening PowerShell?

Yes. Under every command there's a Download .cmd button. It downloads a small file that runs the same command: double-click it to install, then press any key to close the window when it's done.

The first time you run a downloaded file, Windows may say "Windows protected your PC", because the file isn't digitally signed. If you got it from this site, click More info, then Run anyway. To see what it does first, open the .cmd file in a text editor; the command is inside.

### What does the command do? Is it safe?

In order, it:

1. Finds the game folder from Battle.net's install records (`%ProgramData%\Battle.net\Agent\product.db`) and the registry, wherever the game is installed, so you never type a path.
2. Downloads the font from its author's official source (GitHub or Google Drive), showing a progress bar with the size and speed.
3. Checks each download's SHA-256 against the one this site recorded, and stops without installing anything if they differ.
4. Copies the font into the game version's `Fonts` folder under the game's font file names. Files already in the folder are first moved to `yo-wow-fonts-backup` and put back when you remove the fonts.
5. Deletes its temporary files.

It changes nothing outside the `Fonts` folder and doesn't touch the game itself. The full source is public on GitHub.

## Game versions

### Is the command the same for Retail, Classic and Forever?

No. Each game version has its own folder (`_retail_` for Retail, `_forever_` for Forever), so there are Game version tabs above every command: pick yours before you copy. The site remembers your choice.

The Classic tab installs into every Classic version you have: Mists of Pandaria Classic, Classic Era, the Burning Crusade Anniversary realms and mainland China's Titan Reforged.

If you play several versions, switch tabs and run the command once for each. The test realms (PTR) and betas aren't supported.

### Which font files does the game use?

Every version reads the same 19 file names from its `Fonts` folder, and each client language uses its own:

| Client language | Font files |
| --- | --- |
| Traditional Chinese | `blei00d` (interface), `bKAI00M` (quest text, damage), `arheiuhk_bd` and `bHEI01B` (chat), `bHEI00M` (tooltips) |
| Simplified Chinese | `ARKai_T` (interface, quests), `ARHei` (chat, tooltips), `ARKai_C` (damage) |
| Korean | `2002`, `2002B`, `K_Damage`, `K_Pagetext` |
| English and others | `FRIZQT__`, `ARIALN`, `MORPHEUS`, `skurri` |
| Russian | `FRIZQT___CYR`, `MORPHEUS_CYR`, `SKURRI_CYR` |

The commands in the font list replace the files of every language at once, so they work whatever language your game is in. To give quests, chat and so on different fonts, use Mix and preview.

## Troubleshooting

### It says it can't find the game

Install the game with Battle.net and start it at least once, then check that you picked the right Game version tab. If you only have Forever but chose Retail, it won't find it.

### The download is slow or fails

Fonts come from GitHub and Google Drive and range from a few MB to a few dozen; the progress bar shows the speed. If a download fails, run the command again.

Taipei Sans is on Google Drive, which briefly blocks files that many people download. Try again later.

### It says a file isn't the file it should be

The downloaded file differs from the one this site recorded, usually because the font's author updated it. To be safe, the command installs nothing. Please [report it on GitHub](https://github.com/johannjahng/yo-wow-traditional-chinese-fonts/issues); it works again once the site is updated.

### It says this PC can't open .7z files

The Nowar fonts and Sarasa come as `.7z` archives. Windows 11 opens them by itself; on Windows 10, install [7-Zip](https://www.7-zip.org/) and run the command again.

### I installed a font but the game looks the same

- Quit the game completely and start it again; `/reload` doesn't reload fonts.
- Check that you installed into the version you play: the command lists the folders it installed into.
- Addons such as ElvUI, Details! and Plater often set their own fonts; change them in the addon's settings.

### The game froze for a few seconds the first time

The first time the game loads a new font it builds a font cache, which takes a few seconds for a large Chinese font, and only once. The commands clear the old caches (`.slug` and `.slugo` files) when they install or remove fonts.

### Some characters show as boxes

The font lacks those characters. Iansui, Klee One TC and LXGW Marker Gothic miss some rare ones; the font list says so. Pick another font, or fill the gaps with Warcraft Font Merger, below.

## Fonts

### Do I need to run a font through Warcraft Font Merger first?

No. World of Warcraft draws with one font per font file and doesn't borrow missing characters from other fonts. So this site replaces a client language's files only when the font covers that language's characters, and leaves the rest as they are: nothing needs preparing.

[Warcraft Font Merger](https://github.com/nowar-fonts/Warcraft-Font-Merger) is for cases like these:

- Merging a Latin font and a Chinese font into one file. XiHei Partner, for instance, has Latin letters only, and needs merging with LXGW XiHei to work in a Chinese client.
- Filling in characters a font lacks, such as Korean or rare Chinese characters.

### Why do some fonts skip Korean or Simplified Chinese?

Some fonts have no Korean letters (Taipei Sans and the LXGW fonts, for example), and some lack Simplified characters (Iansui). Those languages' files keep the game's own fonts, so Korean names still show.

### How do I suggest another font?

[Open an issue on GitHub](https://github.com/johannjahng/yo-wow-traditional-chinese-fonts/issues/new) and tell the author the font's name, with a link to its official site or download page.

### Medium or Regular?

Game text is usually small. Medium is a little heavier than Regular and stays clearer at small sizes and with outlines; Regular looks finer. Compare them in Mix and preview. Fonts with a single weight list just that one.

### Can I change only the chat or quest font?

Yes. In Mix and preview, untick "Use one font for every part" and pick a font for each part; set the parts you want to keep to Game default.

## Removing fonts

### How do I get the game's own fonts back?

Go to "Remove the fonts" on the font list, pick your game version, and run that command. It deletes the font files this site installed, if they haven't changed since, and puts the original files back.

### I removed the fonts but they're still there

If you had put fonts into the `Fonts` folder some other way before using this site, they were backed up on install and put back on removal. To go fully back to the game's own fonts, quit the game and delete the whole `Fonts` folder, such as `World of Warcraft\_retail_\Fonts` for Retail.

## Other questions

### Can I get banned for this?

Putting fonts into the `Fonts` folder is a long-standing practice among World of Warcraft players, and it doesn't change the game itself. This site isn't affiliated with Blizzard, though, and can't promise anything on its behalf.

### Does it work on a Mac?

The commands run on Windows only. On a Mac, download the font from its official site, rename it to the file names in the table above, and put the files into the game version's `Fonts` folder.

### Problems or suggestions?

Please [report them on GitHub](https://github.com/johannjahng/yo-wow-traditional-chinese-fonts/issues).
