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
- धातुपाठः: the dhatus by gana, with their meanings, the verb forms of all ten lakaras, the krdanta
  forms and uses in literature.
- शब्दरूपाणि: about 9000 nouns with their 24 forms and dictionary meanings.
- Krit suffixes, Ganapatha, Unadi sutras, Phit sutras, Linganushasana, Shiksha, Mahabhashya,
  Paribhashendushekhara, Vaiyakarana Bhushanasara, Paramalaghumanjusha, Vakyapadiya, Tarkasangraha.
- कोशाः: Amarakosha, Halayudha, Akhyata Chandrika, Upasargartha Chandrika, and a look-up (Ctrl+K) in
  Monier-Williams, Apte (Hindi), Shabdakalpadruma, Abhyankar, Shabdartha Kaustubha (Kannada) and others.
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
| Ctrl+D | Go to a dhatu (भू, 01.0001, or a meaning) |
| Ctrl+R | The sutras the selected text refers to |
| Ctrl+E | Search everywhere |
| Ctrl+Shift+E | Search the commentaries |
| Ctrl+K | Look up a word in the dictionaries |
| Ctrl+F, Ctrl+Shift+F | Filter the list, show all again |
| Ctrl+B, Ctrl+Shift+B | Add or remove a bookmark, show the bookmarks |
| Ctrl+N, Ctrl+Shift+N | Write a note, show the notes |
| F4 | Reading window (Alt+Down and Alt+Up read on, Ctrl+F finds, Escape closes) |
| Ctrl+C, Ctrl+Shift+C | Copy the name, copy the whole text |
| F1 | All the keys |

Text can be typed in Devanagari or in another Indian script such as Kannada; it is searched as
Devanagari.

## Running from the source

The easy way on Windows: double-click `run_from_source.cmd`. It finds Python, installs wxPython and
accessible_output2 the first time, and opens the program. When something goes wrong it says what and waits
for a key, so a screen reader can read the message.

By hand: you need Python 3 and wxPython. accessible_output2 lets the program speak through NVDA, JAWS and other
screen readers; without it the program can speak through NVDA when nvdaControllerClient64.dll is next
to the program.

    pip install -r requirements.txt
    pythonw AshtadhyayiExplorer.pyw

Settings, bookmarks and notes are kept in a `data` folder next to the program, or in
`%APPDATA%\AshtadhyayiExplorer` when that folder cannot be written. `--data FOLDER` chooses another.

## Building the program

`build_exe.bat` installs PyInstaller, brings the text data up to date (`tools\fetch_data.py`) and builds
`dist\AshtadhyayiExplorer\AshtadhyayiExplorer.exe`.

## The code

- `AshtadhyayiExplorer.pyw`: starts the program.
- `ashx/mainwin.py`: the Explorer window and its menus.
- `ashx/sections.py`: the tree of folders made from the data files.
- `ashx/search.py`, `ashx/lookup.py`: searching and the dictionaries.
- `ashx/textwin.py`: the reading window. `ashx/forms.py`: accessible dialogs.
- `ashx/datastore.py`: the data files and their updates. `ashx/appstate.py`: settings, bookmarks, notes.
- `ashx/markup.py`, `ashx/translit.py`, `ashx/i18n.py`: the text markup, scripts and menu language.
- `ui.py`: speech through the screen reader.

## License

GNU General Public License v3. The texts are from the
[ashtadhyayi.com data](https://github.com/ashtadhyayi-com/data).
