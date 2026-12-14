# Ashtadhyayi Explorer

An accessible desktop program for reading the texts of [ashtadhyayi.com](https://ashtadhyayi.com) with a
screen reader such as NVDA. It works like Windows Explorer: every text is a folder, every sutra, dhatu
or word is an item, and the details of the selected item are shown beside the list.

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
- The Dhatu search window (Ctrl+D, and Search everywhere): type a dhatu (भू, 01.0001, a meaning) or a
  form such as पठति, पठ्यते, पाठयति, पिपठिषति, पठितः or आगच्छति and get the dhatu, the kind (णिजन्तम्,
  कर्मणि), lakara, pada, purusha and vachana (or the krt suffix and gender). The window has, in Tab order,
  the search box, the results (one per line) and the details of the selected result: its मुख्यरूपाणि
  (main forms) first, then the table the form is in. Enter opens the main forms of the dhatu in the
  Explorer; Alt+T opens the table of the form, Ctrl+P its prakriya. It knows all
  the forms above, about four million, and takes off an upasarga, also with the common vowel sandhi
  (उपागच्छत्, अभ्यगच्छत्). The first time it reads the forms for about half a minute (in the background
  when the program starts, or while the installer gets the data) and keeps an index of 30 MB in the
  data folder; the window shows how far it is and searches again when it is ready.
- शब्दरूपाणि: about 9000 nouns with their 24 forms and dictionary meanings.
- Krit suffixes, Ganapatha, Unadi sutras, Phit sutras, Linganushasana, Shiksha, Mahabhashya,
  Paribhashendushekhara, Vaiyakarana Bhushanasara, Paramalaghumanjusha, Vakyapadiya, Tarkasangraha.
- कोशाः: Amarakosha, Halayudha, Akhyata Chandrika, Upasargartha Chandrika, and the Dictionaries window
  (Ctrl+K) that looks a word up in all the dictionaries at once: the search box, then a line for each
  dictionary that has the word, then its entries. A word that is not found gives the words that start
  like it. The dictionaries are put into an index of about 120 MB in the data folder once (about 20
  seconds, in the background); after that a look-up is instant. The meanings come by language: Sanskrit first (Shabdakalpadruma,
  Bharati kosha), then Kannada (Shabdartha Kaustubha), Hindi (Apte) and English (Abhyankar,
  Monier-Williams, Lanman and others). Alt+Down and Alt+Up go from one dictionary to the next.
- Your own bookmarks and study notes.

The texts can be shown in Devanagari, Kannada, Telugu, Malayalam, Tamil, Gujarati, Bengali,
Gurmukhi, Oriya or IAST (View, Script). The menus can be in English or Sanskrit (Settings).

## Keys

| Key | What it does |
| --- | --- |
| Enter | Open a folder, or read the item in the reading window |
| Backspace | Up one level |
| Alt+Left, Alt+Right | Back, forward |
| Ctrl+PageDown, Ctrl+PageUp | Next or previous in the same place: on Kashika, the Kashika of the next sutra |
| Ctrl+G | Go to a sutra (1.1.1, or its first words) |
| Ctrl+P | The prakriya of a form, step by step with the sutras (Enter on a step goes to its sutra) |
| Ctrl+D | The Dhatu search window: a dhatu (भू, 01.0001, or a meaning), or the dhatu of a verb form: पठति is पठ्, कर्तरि, लट्, परस्मैपदम्, प्रथमपुरुषः, एकवचनम्. Enter opens its मुख्यरूपाणि |
| Ctrl+R | The sutras the selected text refers to |
| Ctrl+E | Search everywhere |
| Ctrl+Shift+E | Search the commentaries |
| Ctrl+K | The Dictionaries window; in the details box and the reading window, it looks up the word at the cursor |
| Alt+S, Alt+R, Alt+D | In the Dhatu search and Dictionaries windows: the search box, the results, the details. Escape hides the window and keeps its results |
| Alt+Down, Alt+Up | In the meanings of a word: the next or previous dictionary |
| Ctrl+I | Where am I: the place and the number of the item |
| Ctrl+1 to Ctrl+6 | Sutras, dhatus, noun forms, krit suffixes, ganapatha, dictionaries |
| Ctrl+F, Ctrl+Shift+F | Filter the list, show all again |
| Ctrl+B, Ctrl+Shift+B | Add or remove a bookmark, show the bookmarks |
| Ctrl+N, Ctrl+Shift+N | Write a note, show the notes |
| F4 | Reading window (Alt+Down and Alt+Up read on, Ctrl+F finds, Escape closes) |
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

Settings, bookmarks and notes are kept in a `data` folder next to the program, or in
`%APPDATA%\AshtadhyayiExplorer` when that folder cannot be written. `--data FOLDER` chooses another.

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
- `build_installer.cmd` runs `build_exe.bat`, then makes the installer
  `dist\AshtadhyayiExplorer-1.1.0-setup.exe` from `installer\AshtadhyayiExplorer.nsi`. It needs
  [NSIS 3](https://nsis.sourceforge.io) on the computer. The version comes from `ashx\__init__.py`.

The installer needs no administrator rights: it installs for the person who runs it, in
`%LOCALAPPDATA%\Programs\AshtadhyayiExplorer`, with shortcuts in the Start menu (and on the desktop
if chosen). It can be uninstalled from Settings, Apps; the uninstaller removes the texts and asks
before it removes the settings, bookmarks and notes.

## The code

- `AshtadhyayiExplorer.pyw`: starts the program.
- `ashx/mainwin.py`: the Explorer window and its menus.
- `ashx/sections.py`: the tree of folders made from the data files.
- `ashx/search.py`, `ashx/lookup.py`: searching and the dictionaries.
- `ashx/textwin.py`: the reading window. `ashx/forms.py`: accessible dialogs.
- `ashx/datastore.py`: the data files and their updates. `ashx/getdata.py`: downloading the texts (first
  start, installer, updates). `ashx/appstate.py`: settings, bookmarks, notes.
- `installer/AshtadhyayiExplorer.nsi`: the NSIS installer.
- `ashx/markup.py`, `ashx/translit.py`, `ashx/i18n.py`: the text markup, scripts and menu language.
- `ui.py`: speech through the screen reader.

## License

GNU General Public License v3. The texts are from the
[ashtadhyayi.com data](https://github.com/ashtadhyayi-com/data).
