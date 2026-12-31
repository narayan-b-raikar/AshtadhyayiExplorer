# Ashtadhyayi Explorer, an accessible desktop explorer for the texts of ashtadhyayi.com.
# License: GNU General Public License v3 (GPL-3.0)

"""Language of menus and messages: English, or Sanskrit (संस्कृतम्) for the common words.

_() gives the Sanskrit text when Sanskrit is chosen and a translation is known, else the English text.
L(sanskrit, english) names a section: in English it is "सूत्रपाठः (Sutra text)", in Sanskrit only the
Sanskrit name.
"""

import builtins

LANGUAGES = (("en", "English"), ("sa", "संस्कृतम् (Sanskrit)"))
_current = "en"

SANSKRIT = {
    # menus
    "&File": "&सञ्चिका", "&Go": "&गमनम्", "F&ind": "&अन्वेषणम्", "&Bookmarks": "&स्मृतिचिह्नानि",
    "&Notes": "&टिप्पण्यः", "&View": "&दर्शनम्", "&Tools": "&साधनानि", "&Help": "&सहायता",
    "Check for &data updates...": "&दत्तांशनवीकरणम्...", "Open the &data folder": "दत्तांशकोशं &उद्घाटय",
    "E&xit\tAlt+F4": "&निर्गमः\tAlt+F4",
    "&Open (Enter)": "&उद्घाटय (Enter)", "&Up one level (Backspace)": "&उपरि गच्छ (Backspace)",
    "&Back\tAlt+Left": "&पृष्ठतः\tAlt+Left", "&Forward\tAlt+Right": "&अग्रतः\tAlt+Right",
    "&Home\tAlt+Home": "&मुखपृष्ठम्\tAlt+Home",
    "&Next in the same place\tCtrl+PgDn": "&अग्रिमम्\tCtrl+PgDn",
    "&Previous in the same place\tCtrl+PgUp": "&पूर्वतनम्\tCtrl+PgUp",
    "Go to &sutra...\tCtrl+G": "&सूत्रं गच्छ...\tCtrl+G", "Go to &dhatu...\tCtrl+D": "&धातुं गच्छ...\tCtrl+D",
    "&References in the text...\tCtrl+R": "&सन्दर्भाः...\tCtrl+R",
    "&Search everywhere...\tCtrl+E": "&सर्वत्र अन्विष्य...\tCtrl+E",
    "&Sections": "&विभागाः", "&Where am I\tCtrl+I": "&अहं कुत्र\tCtrl+I",
    "Next dictionary\tAlt+Down": "अग्रिमः कोशः\tAlt+Down", "Previous dictionary\tAlt+Up": "पूर्वतनः कोशः\tAlt+Up",
    "Look up the word in the dictionaries\tCtrl+K": "पदं कोशेषु पश्य\tCtrl+K",
    "Downloading the texts": "ग्रन्थानाम् अवतारणम्",
    "Search the &commentaries...\tCtrl+Shift+E": "&व्याख्यानान्वेषणम्...\tCtrl+Shift+E",
    "Look up in the &dictionaries...\tCtrl+K": "&कोशान्वेषणम्...\tCtrl+K",
    "&Filter this list...\tCtrl+F": "&सूचीं छिन्धि...\tCtrl+F", "&Clear the filter\tCtrl+Shift+F": "&छेदनं निवारय\tCtrl+Shift+F",
    "&Add or remove bookmark\tCtrl+B": "&स्मृतिचिह्नं योजय/निष्कासय\tCtrl+B",
    "&Show bookmarks\tCtrl+Shift+B": "स्मृतिचिह्नानि &दर्शय\tCtrl+Shift+B",
    "&Write a note...\tCtrl+N": "&टिप्पणीं लिख...\tCtrl+N", "&Show notes\tCtrl+Shift+N": "टिप्पणीः &दर्शय\tCtrl+Shift+N",
    "&Reading tab\tF4": "&पठनपत्रकम्\tF4", "T&abs": "&पत्रकाणि",
    "&Close the tab\tCtrl+W": "पत्रकं &पिधेहि\tCtrl+W", "Close the tab": "पत्रकं पिधेहि",
    "Next tab (Ctrl+Tab)": "अग्रिमं पत्रकम् (Ctrl+Tab)", "Previous tab (Ctrl+Shift+Tab)": "पूर्वतनं पत्रकम् (Ctrl+Shift+Tab)",
    "Between the list and the tab (F6)": "सूची पत्रकं च (F6)", "&Dictionaries to use...": "प्रयोज्याः &कोशाः...",
    "Dictionaries to use": "प्रयोज्याः कोशाः", "&Dictionaries...\tCtrl+K": "&कोशाः...\tCtrl+K", "&Copy the text\tCtrl+Shift+C": "पाठं &प्रतिलिख\tCtrl+Shift+C",
    "Copy the &name\tCtrl+C": "&नाम प्रतिलिख\tCtrl+C", "Open on the &website": "&जालपुटे उद्घाटय",
    "&Script": "&लिपिः", "&Western digits (0-9)": "&पाश्चात्त्याङ्काः (0-9)",
    "&Settings...\tCtrl+,": "&विन्यासाः...\tCtrl+,", "Open the &error log": "&दोषपत्रम् उद्घाटय",
    "&Keys\tF1": "&कुञ्जिकाः\tF1", "&About": "&परिचयः",
    "&Export to Word or PDF...\tCtrl+Shift+S": "Word अथवा PDF &निर्यातय...\tCtrl+Shift+S",
    "&Save a backup...": "&सुरक्षाप्रतिं रक्ष...", "&Bring back a backup...": "सुरक्षाप्रतिं &पुनः आनय...",
    "Save a backup": "सुरक्षाप्रतिं रक्ष", "Bring back a backup": "सुरक्षाप्रतिं पुनः आनय",
    "Bring notes and settings from another &copy...": "अन्यस्याः प्रतेः टिप्पणीः विन्यासान् च &आनय...",
    # the menus of the Applications key
    "&Copy the selected text\tCtrl+C": "वृतं पाठं प्रतिलिख\tCtrl+C", "Select &all\tCtrl+A": "सर्वं वृणु\tCtrl+A",
    "Add a &bookmark\tCtrl+B": "स्मृतिचिह्नं योजय\tCtrl+B",
    "Remove the &bookmark\tCtrl+B": "स्मृतिचिह्नं निष्कासय\tCtrl+B",
    # words
    "Home": "मुखपृष्ठम्", "Details": "विवरणम्", "Items": "विषयाः", "Loading...": "आनीयते...",
    "Empty": "रिक्तम्", "Settings": "विन्यासाः", "OK": "अस्तु", "Cancel": "निरस्य", "Close": "पिधेहि",
    "Bookmark added.": "स्मृतिचिह्नं योजितम्।", "Bookmark removed.": "स्मृतिचिह्नं निष्कासितम्।",
    "This list is empty.": "इयं सूची रिक्ता।",
    "No item has {text}. Ctrl+Shift+F shows all.": "{text} इति कस्मिंश्चिदपि नास्ति। Ctrl+Shift+F सर्वं दर्शयति।",
    "New texts of ashtadhyayi.com are available.": "ashtadhyayi.com इत्यस्य नूतनाः पाठाः लभ्यन्ते।",
    "Check for new texts of ashtadhyayi.com when the program starts (once a day)":
        "आरम्भे ashtadhyayi.com इत्यस्य नूतनपाठान् परीक्षस्व (दिने एकवारम्)",
    "Introduction": "उपोद्घातः", "Chapter": "प्रकरणम्",
    "Every word of the sutras (from their padaccheda), with the sutras it is in.":
        "सूत्राणां प्रत्येकं पदम् (पदच्छेदात्), यत्र सूत्रेषु अस्ति तैः सह।",
    "Copied.": "प्रतिलिखितम्।", "Saved.": "रक्षितम्।", "Search": "अन्वेषणम्",
    "{n} items": "{n} विषयाः", "1 item": "१ विषयः", "Not found.": "न लब्धम्।",
    "Top level.": "अग्रस्तरः।", "No more history.": "इतिहासः नास्ति।",
    "Sutra number (for example 1.1.1)": "सूत्रसङ्ख्या (यथा 1.1.1)",
    "Language of menus": "मेनूभाषा", "Script of the texts": "पाठलिपिः",
    "Adhyaya": "अध्यायः", "Pada": "पादः", "Kanda": "काण्डः", "Sutra": "सूत्रम्", "Dhatu": "धातुः", "Word": "शब्दः",
    "Your note": "टिप्पणी", "Added": "योजितम्", "Searching...": "अन्विष्यते...", "No more items.": "अन्ये विषयाः न सन्ति।",
    "Go to sutra": "सूत्रं गच्छ", "Go to dhatu": "धातुं गच्छ", "References": "सन्दर्भाः", "Dictionaries": "कोशाः",
    "Look up in the dictionaries": "कोशान्वेषणम्", "Search everywhere": "सर्वत्र अन्विष्य",
    "Search the commentaries": "व्याख्यानान्वेषणम्", "Filter": "छेदनम्", "Keys": "कुञ्जिकाः", "About": "परिचयः",
    "Write a note": "टिप्पणीं लिख", "Font size": "अक्षरपरिमाणम्", "{n} found.": "{n} लब्धानि।",
}


def install(language="en"):
    """Install _() for the language (en or sa)."""
    global _current
    _current = language if language in dict(LANGUAGES) else "en"
    if _current == "sa":
        builtins.__dict__["_"] = lambda text: SANSKRIT.get(text, text)
    else:
        builtins.__dict__["_"] = lambda text: text
    return _current


def language():
    return _current


def L(sanskrit, english):
    """The name of a section in the chosen language."""
    if _current == "sa" or not english:
        return sanskrit
    return f"{sanskrit} ({english})"


builtins.__dict__.setdefault("_", lambda text: text)
