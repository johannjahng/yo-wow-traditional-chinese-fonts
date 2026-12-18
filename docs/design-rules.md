# Design Rules

## Commands

- Every install and remove command is one line that can be pasted into
  PowerShell and run as is, on any computer: it finds the game by itself, from
  Battle.net's install records or the registry, never from a fixed path.
- A command shows a progress bar while it downloads, with the size and speed, so
  that a slow download doesn't look stuck.
- The game versions are Retail (正式版, 正式服), Classic (經典版, 怀旧服) and
  World of Warcraft: Forever (永恆, 无限). Where the commands differ by version,
  a tab per version switches between them.
- A command replaces only the font files of the client languages whose
  characters the font covers, and leaves the others as the game has them, so
  that no font needs Warcraft Font Merger first.
- There is one remove command for every font, and it restores the files the
  install replaced.
- Next to each command, a `.cmd` file runs it for people who would rather
  double-click a file than open PowerShell.

## Site

- The site is in Traditional Chinese, Simplified Chinese and English, listed in
  that order. In Chinese it calls Traditional Chinese 傳統中文, or 傳中 for
  short (传统中文 and 传中 on the Simplified Chinese pages).
- The site's name is Yo 魔獸世界字型 in Traditional Chinese, Yo 魔兽世界字体 in
  Simplified Chinese and Yo WoW Fonts in English.
- It looks like classic World of Warcraft: dark framed panels, gold headings,
  parchment and red buttons, drawn in CSS without the game's art. The site's
  name, the tagline under it and the page links at the top use Goodmountain for
  Latin letters and digits, headings use Germania One, and all of them use
  王漢宗中隸書繁 for Chinese. Body text uses 珍奶圓體 (jf open 粉圓 with the
  characters it lacks from 資源圓體), and commands and code use Monaspace
  Krypton.
- The font list has a table of contents that follows the reader down the page.
- A font with both Medium and Regular offers both, Medium first; a font with
  only one weight offers that one.
- On the Chinese pages, a font with a Chinese name shows that name.
- Each font lists the languages it supports: 傳中, 簡中, 日文, 韓文, 英文等
  and 俄文, with Japanese and Korean on their own.
- Every font links to its official source, where its original files can be
  downloaded.
- The site links to the GitHub repository and its issues, and names the author,
  Johann 約翰. A page of its own lists every font's license and the credits.
- The preview page lets each part of the game, such as quests and chat, have its
  own font and weight, or all share one, previews it live, and makes the command
  for it.

[Back to the README](../README.md)
