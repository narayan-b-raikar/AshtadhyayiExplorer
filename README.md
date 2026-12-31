# Ashtadhyayi Explorer

An accessible desktop program for reading the texts of [ashtadhyayi.com](https://ashtadhyayi.com) with a
screen reader such as NVDA. It works like Windows Explorer: every text is a folder, every sutra, dhatu
or word is an item, and the details of the selected item are shown beside the list.

Everything opens in this one window, as in Notebook Library: the reading tab, the Dhatu search, the
Dictionaries and the keys open as tabs beside the Explorer list, so Alt+Tab lists the program once.
F6 moves between the list and the open tab, Ctrl+Tab and Ctrl+Shift+Tab go to the next and previous
tab, and Ctrl+W closes a tab (Escape closes a reading tab too).

All the text data comes with the program, so it works without internet. File, Check for data updates
downloads only the files that changed on ashtadhyayi.com.

## What is inside

- सूत्रपाठः: the 3983 sutras of Panini by adhyaya and pada. Each sutra shows its words (padaccheda),
  kind, anuvritti, adhikara and meaning, and opens to its commentaries: Kashika, Nyasa, Padamanjari,
  Mahabhashya, Siddhanta Kaumudi, Balamanorama, Tattvabodhini, Laghu Siddhanta Kaumudi, Vasu's English
  and more, with the vartikas and uses in literature.
- माहेश्वरसूत्राणि and प्रत्याहाराः.
- धातुपाठः: the dhatus by gana, with their meanings and uses in literature, and all their forms as
  ashtadhyayi.com lists them. Each dhatu has the folders कर्तरि प्रयोगः (active), कर्मणि / भावे प्रयोगः
  (passive and impersonal) and कृदन्तरूपाणि (krdantas), then the same three for णिजन्तम् (causative),
  सन्नन्तम् (desiderative), यङन्तम् and यङ्लुगन्तम् (intensive), when the data has them. The first item,
  मुख्यरूपाणि (Main forms), says the main forms of every kind in one short text (भवति, भूयते, भावयति,
  बुभूषति, बोभूयते, बोभवीति, भूतः, भूत्वा, भवितुम्), and कृदन्तरूपाणि, पूर्वसङ्ग्रहः is the older list of
  krdantas of ashtadhyayi.com, where some words differ (मोदितः beside मुदितः). A table of a
  lakara has its first form in its name (लट् परस्मैपदम्: भवति), so the list can be read like a summary,
  and a krdanta has its words in its name (क्त: भूतः, भूता, भूतम्). Ctrl+PageDown and Ctrl+PageUp go to
  the same table or krdanta of the next and previous dhatu.
- The prakriya of a form, step by step (Ctrl+P on a table of forms or a krdanta): each line is the form
  as it stands, then the number and words of the sutra that made the change; Enter goes to the sutra.
  It is made on this computer by [Vidyut](https://github.com/ambuda-org/vidyut) (the `vidyut` Python
  package), the engine ashtadhyayi.com runs in the browser, with the website's list of dhatus with
  accents (dhatu/vidyut/vidyut_dhatupatha_5.tsv). Krdantas with स्य or in the passive (स्य-शतृ,
  भावकर्म-शानच् and the like) have no prakriya yet: this version of the package cannot make them.
- The Dhatu search tab (Ctrl+D, and Search everywhere): type a dhatu (भू, 01.0001, a meaning) or a
  form such as पठति, पठ्यते, पाठयति, पिपठिषति, पठितः or आगच्छति and get the dhatu, the kind (णिजन्तम्,
  कर्मणि), lakara, pada, purusha and vachana (or the krt suffix and gender). The tab has, in Tab order,
  the results (one per line), the details of the selected result: its मुख्यरूपाणि (main forms) first,
  then the table the form is in, and then the search box for the next search. Enter opens the main forms of the dhatu in the
  Explorer; Alt+T opens the table of the form, Ctrl+P its prakriya. It knows all
  the forms above, about four million, and takes off an upasarga, also with the common vowel sandhi
  (उपागच्छत्, अभ्यगच्छत्). The first time it reads the forms for about half a minute (in the background
  when the program starts, or while the installer gets the data) and keeps an index of 30 MB in the
  data folder; the tab shows how far it is and searches again when it is ready.
- शब्दरूपाणि: about 9000 nouns with their 24 forms and dictionary meanings.
- Krit suffixes, Ganapatha, Unadi sutras, Phit sutras, Linganushasana, Shiksha, Mahabhashya,
  Paribhashendushekhara, Vaiyakarana Bhushanasara, Paramalaghumanjusha, Vakyapadiya, Tarkasangraha.
- कोशाः: Amarakosha, Halayudha, Vaijayanti, Akhyata Chandrika, Upasargartha Chandrika, and the
  Dictionaries tab (Ctrl+K) that looks a word up in all the dictionaries at once: a line for each
  dictionary that has the word, its entries, and then the search box, so after reading the entries
  Tab goes to the box for the next word. A word in the Amarakosha, Halayudha or Vaijayanti comes with
  its gender, meaning, synonyms and verse (अमर (पुंलिङ्गम्): देवः, its पर्यायाः, and 1.1.7 with the
  verse). A word that is not found gives the words that start like it. The dictionaries are put into
  an index of about 250 MB in the data folder once (about 40 seconds, in the background); after that a
  look-up is instant. The meanings come in this order: Shabdakalpadruma, Vachaspatyam and Bharati
  kosha first, then the koshas (Amarakosha, Halayudha, Vaijayanti, Abhidhanaratnamala), then
  Kridantarupamala, then Kannada (Shabdartha Kaustubha), then Hindi (Apte first, then any other Hindi
  dictionary), then English (Abhyankar, Apte, Monier-Williams, Macdonell, Wilson and others) and English
  to Sanskrit. The German, French and Latin dictionaries are used only when
  they are chosen in View, Dictionaries to use (Alt+H in the Dictionaries tab). Alt+Down and Alt+Up
  in the list or the entries, or Ctrl+PageDown and Ctrl+PageUp anywhere in the tab, go to the next or
  previous dictionary: its entries get the focus, and its name and first line are spoken at once.
- Home in the order of the website's menu, with the commentaries as books, the sutras by kind, every
  word of the sutras and the sutras in the orders of the Kaumudis and other books. Noun forms show
  their prakriya step by step (Ctrl+R lists its sutras).
- Texts, commentaries and dictionaries that the website adds later appear by themselves after the
  texts are updated (under "More texts of the website" when the program does not know them). Once a
  day at start the program looks for new texts without a word and asks only when there are some
  (Settings can turn this off).
- Your own bookmarks and study notes.

The texts can be shown in Devanagari, Kannada, Telugu, Malayalam, Tamil, Gujarati, Bengali,
Gurmukhi, Oriya or IAST (View, Script). The menus can be in English or Sanskrit (Settings).

## Portable, or installed

There are two ways to have the program, with the same files:

- **Portable**: take the folder out of `AshtadhyayiExplorer-<version>-portable.zip` to any place (Documents, a USB drive, a folder with a
  Kannada name) and open `AshtadhyayiExplorer.exe`. Nothing is kept anywhere else on the computer. To move it, close the program and move
  the whole folder.
- **Installed**: `AshtadhyayiExplorer-<version>-setup.exe`, with shortcuts in the Start menu and an uninstaller.

```
AshtadhyayiExplorer\
    AshtadhyayiExplorer.exe      starts the program
    portable.txt               only in a portable copy: it keeps the program inside this folder
    _internal\                 the program: a new version replaces it
    data\                      everything of yours, and nothing else is ever written:
        settings.json, userdata.json (notes and bookmarks), backups\ (a copy of them for every day)
        textdata\ (the texts), koshaindex.db and verbindex.bin (the indexes), cache\, errors.log
```

- **A new version**: take the new zip out over the same folder, or run the new installer and choose that folder. Both
  leave `data` alone. Do not delete the old folder first.
- **From an older or an installed copy**: a copy that starts for the first time finds the notes and settings of the one
  used before and asks whether to copy them. The old ones stay where they are. Later: File, Bring notes and settings from
  another copy.
- When a portable copy cannot write into its folder (a locked USB drive, or opened from inside the zip) it says so and does
  not start, instead of writing somewhere else. An installed copy uses `%APPDATA%\AshtadhyayiExplorer` then, as before.
- Tarkakosha Explorer has the same layout in its own folder. Even when both are put into one folder they do not use each other's data.

## Keys

| Key | What it does |
| --- | --- |
| F6 | Between the Explorer list and the open tab |
| Ctrl+Tab, Ctrl+Shift+Tab | The next or previous tab |
| Ctrl+W | Close the tab (the Dhatu search and the Dictionaries keep their results for the next Ctrl+D or Ctrl+K) |
| Enter | Open a folder, or read the item in the reading tab |
| Backspace | Up one level |
| Alt+Left, Alt+Right | Back, forward |
| Ctrl+PageDown, Ctrl+PageUp | Next or previous in the same place: on Kashika, the Kashika of the next sutra |
| Ctrl+G | Go to a sutra (1.1.1, or its first words) |
| Ctrl+P | The prakriya of a form, step by step with the sutras (Enter on a step goes to its sutra) |
| Ctrl+D | The Dhatu search tab: a dhatu (भू, 01.0001, or a meaning), or the dhatu of a verb form: पठति is पठ्, कर्तरि, लट्, परस्मैपदम्, प्रथमपुरुषः, एकवचनम्. Enter opens its मुख्यरूपाणि |
| Ctrl+R | The sutras the selected text refers to |
| Ctrl+E | Search everywhere |
| Ctrl+Shift+E | Search the commentaries |
| Ctrl+K | The Dictionaries tab; in the details box and the reading tab, it looks up the word at the cursor |
| Alt+S, Alt+R, Alt+D | In the Dhatu search and Dictionaries tabs: the search box, the results, the details. Escape goes back where you came from and keeps the results |
| Alt+Down, Alt+Up | In the results or details of a search: the next or previous result (in the Dictionaries, the next dictionary), read at once |
| Ctrl+PageDown, Ctrl+PageUp | The same from anywhere in the Dhatu search or Dictionaries tab |
| Ctrl+Shift+S | Export texts with the commentaries you choose to Word (headings, for screen readers) or PDF (for printing and reading with the eyes) |
| Ctrl+I | Where am I: the place and the number of the item |
| Ctrl+1 to Ctrl+6 | Sutras, dhatus, noun forms, krit suffixes, ganapatha, dictionaries |
| Ctrl+F, Ctrl+Shift+F | Filter the list, show all again |
| Ctrl+B, Ctrl+Shift+B | Add or remove a bookmark, show the bookmarks |
| Ctrl+N, Ctrl+Shift+N | Write a note, show the notes |
| F4 | Reading tab (Alt+Down and Alt+Up read on, Ctrl+F finds, Escape closes) |
| Applications key, Shift+F10, right click | A menu of what can be done with the selected item, result, step or text |
| Ctrl+C, Ctrl+Shift+C | Copy the name, copy the whole text |
| F1 | All the keys |

Text can be typed in Devanagari or in another Indian script such as Kannada; it is searched as
Devanagari.

## Running from the source

The easy way on Windows: double-click `run_from_source.cmd`. It finds Python, installs wxPython,
accessible_output2 and vidyut (the grammar engine for the prakriya) the first time, and opens the program. When something goes wrong it says what and waits
for a key, so a screen reader can read the message.

By hand: you need Python 3, wxPython and vidyut. accessible_output2 lets the program speak through NVDA, JAWS and other
screen readers; without it the program can speak through NVDA when nvdaControllerClient64.dll is next
to the program.

    pip install -r requirements.txt
    pythonw AshtadhyayiExplorer.pyw

Settings, bookmarks and notes are kept in the folder `data` next to the program. `--data FOLDER` chooses another.

## The texts

The program and its installer do not contain the texts of ashtadhyayi.com. They are downloaded from
[GitHub](https://github.com/ashtadhyayi-com/data) into the data folder:

- while the program is installed (the part "Download the texts now" of the installer);
- when the program starts and finds no texts: it says how much there is and asks first;
- later, new and changed texts with File, Check for data updates.

`AshtadhyayiExplorer.exe --get-data` (or `pythonw AshtadhyayiExplorer.pyw --get-data`) only downloads
the texts and exits; the installer runs it. The `textdata` folder of this repository is used when the
program runs from the source; `tools\fetch_data.py` brings it up to date.

## Building the program and the installer

- `build_exe.bat` installs PyInstaller and builds the program folder
  `dist\AshtadhyayiExplorer\AshtadhyayiExplorer.exe` (without the texts).
- `build_installer.cmd` runs `build_exe.bat`, then makes the zip of the portable copy
  `dist\AshtadhyayiExplorer-1.7.0-portable.zip` and the installer
  `dist\AshtadhyayiExplorer-1.7.0-setup.exe` from `installer\AshtadhyayiExplorer.nsi`. It needs
  [NSIS 3](https://nsis.sourceforge.io) on the computer. The version comes from `ashx\__init__.py`.
- On GitHub, publishing a release (with a tag such as V1.5.0) builds the program from that tag and adds
  `AshtadhyayiExplorer-<version>-setup.exe` and `AshtadhyayiExplorer-<version>-portable.zip` to the
  release after a few minutes. For a release that was published without them, run the workflow
  "Windows check and build" by hand (Actions, Run workflow) with the release's tag. Set the version in
  `ashx\__init__.py` before making the release.

The installer needs no administrator rights: it installs for the person who runs it, in
`%LOCALAPPDATA%\Programs\AshtadhyayiExplorer`, with shortcuts in the Start menu (and on the desktop
if chosen). It can be uninstalled from Settings, Apps; the uninstaller removes the texts and asks
before it removes the settings, bookmarks and notes.

## The code

- `AshtadhyayiExplorer.pyw`: starts the program.
- `ashx/mainwin.py`: the main window: the Explorer, the tabs and the menus.
- `ashx/searchwin.py`: the Dhatu search and Dictionaries tabs.
- `ashx/sections.py`: the tree of folders made from the data files.
- `ashx/search.py`, `ashx/lookup.py`: searching and the dictionaries.
- `ashx/textwin.py`: the reading tab. `ashx/forms.py`: accessible dialogs.
- `ashx/datastore.py`: the data files and their updates. `ashx/getdata.py`: downloading the texts (first
  start, installer, updates). `ashx/appstate.py`: settings, bookmarks, notes. `ashx/backup.py`: the backup.
- `ashx/portable.py`, `ashx/firststart.py`: where the files are, the first start and copying from another copy
  (the same in Tarkakosha Explorer).
- `ashx/exportwin.py`, `ashx/export.py`: the dialogs of the export, and the Word and PDF files (the same in Tarkakosha
  Explorer); `ashx/exporting.py`: the texts and commentaries for them. The PDF is made by Microsoft Edge, without a window.
- `installer/AshtadhyayiExplorer.nsi`: the NSIS installer.
- `ashx/markup.py`, `ashx/translit.py`, `ashx/i18n.py`: the text markup, scripts and menu language.
- `ui.py`: speech through the screen reader.
- `tests/`: `test_lookup.py` checks the dictionaries, `test_window.py` the window, its tabs and keys
  (with wxPython). GitHub Actions runs both on Windows and builds the program
  (`.github/workflows/windows.yml`); `test_portable.py` checks the data folder, `test_export.py` the Word and PDF files, and `check_portable_build.py` the built zip and installer. The
  portable copy and the installer are kept with the run for 30 days.

## License

GNU General Public License v3. The texts are from the
[ashtadhyayi.com data](https://github.com/ashtadhyayi-com/data).
