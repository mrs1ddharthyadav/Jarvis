"""Built-in skill packs: what Jarvis can do inside specific apps.

Each command has:
  id       short name (also what Claude uses)
  desc     what it does
  phrases  regexes (full match on the normalized command); (?P<arg>...) captures a value
  steps    what to do, separated by "|":
             "ctrl+d"           press keys        "wait 0.5"     pause
             "type {arg}"       type text         "url x://y"    open address in the browser
             "call fn"          run a special function in skills.py
  say      spoken reply ("{arg}" is filled in)
  anywhere true = works even when the app isn't in front (Jarvis brings it forward)
  confirm  question to ask first (risky commands)
"""


def browser_commands(scheme: str) -> list[dict]:
    return [
        # tabs
        dict(id="new_tab", desc="open a new tab", phrases=[r"(?:open )?(?:a )?new tab"], steps="ctrl+t", say="New tab."),
        dict(id="close_tab", desc="close the current tab", phrases=[r"close (?:this |the |current )?tab"], steps="ctrl+w", say="Closed the tab."),
        dict(id="reopen_tab", desc="reopen the last closed tab", phrases=[r"(?:reopen|restore|undo close)(?: the)?(?: last)?(?: closed)? tab"], steps="ctrl+shift+t", say="Reopened it.", anywhere=True),
        dict(id="next_tab", desc="go to the next tab", phrases=[r"next tab", r"switch (?:to )?(?:the )?next tab"], steps="ctrl+tab", say="Next tab."),
        dict(id="previous_tab", desc="go to the previous tab", phrases=[r"previous tab", r"last tab"], steps="ctrl+shift+tab", say="Previous tab."),
        dict(id="switch_tab_number", desc="switch to tab number N", phrases=[r"(?:switch to |go to |open )?tab (?:number )?(?P<arg>\d|one|two|three|four|five|six|seven|eight|last)", r"(?:switch to |go to )?(?:the )?(?P<arg>first|second|third|fourth|fifth|sixth|seventh|eighth|last) tab"], steps="call switch_tab_number", say="", anywhere=True),
        dict(id="switch_tab", desc="switch to the tab whose title matches", phrases=[r"(?:switch|go|change) to (?:the )?(?P<arg>.+?) tab", r"(?:switch|go) to tab (?P<arg>.+)", r"find (?:the )?tab (?P<arg>.+)"], steps="ctrl+shift+a | wait 0.6 | type {arg} | wait 0.5 | enter", say="Switched to {arg}.", anywhere=True),
        dict(id="duplicate_tab", desc="duplicate the current tab", phrases=[r"duplicate (?:this |the )?tab"], steps="ctrl+l | wait 0.1 | alt+enter", say="Duplicated the tab."),
        dict(id="new_window", desc="open a new browser window", phrases=[r"(?:open )?(?:a )?new (?:browser )?window"], steps="ctrl+n", say="New window."),
        dict(id="incognito", desc="open a private/incognito window", phrases=[r"(?:open )?(?:an? )?(?:new )?(?:incognito|private|inprivate)(?: window| tab| mode)?"], steps="ctrl+shift+n", say="Private window open.", anywhere=True),
        # page
        dict(id="save_page", desc="download/save the current page to Downloads", phrases=[r"(?:download|save) (?:this |the |current )?(?:page|website|webpage|site|article|tab)", r"save (?:this |the )?page (?:offline|as html)"], steps="ctrl+s | call wait_save_dialog | enter", say="Saved the page to your Downloads folder.", anywhere=True),
        dict(id="bookmark", desc="bookmark the current tab", phrases=[r"bookmark (?:this |the |current )?(?:tab|page|site|website)?", r"(?:add|save) (?:this |the )?(?:tab |page )?(?:to |as a )?bookmarks?"], steps="ctrl+d | wait 0.9 | enter", say="Bookmarked.", anywhere=True),
        dict(id="bookmark_all", desc="bookmark all open tabs", phrases=[r"bookmark all (?:the |my )?(?:open )?tabs"], steps="ctrl+shift+d", say="Choose a folder for all tabs.", anywhere=True),
        dict(id="hide_bookmarks", desc="hide the bookmarks bar", phrases=[r"hide (?:the )?bookmarks?(?: bar)?", r"(?:turn off|close) (?:the )?bookmarks? bar"], steps="call bookmarks_bar_hide", say="", anywhere=True),
        dict(id="show_bookmarks", desc="show the bookmarks bar", phrases=[r"show (?:the )?bookmarks?(?: bar)?", r"(?:turn on|open) (?:the )?bookmarks? bar", r"unhide (?:the )?bookmarks?(?: bar)?"], steps="call bookmarks_bar_show", say="", anywhere=True),
        dict(id="bookmark_manager", desc="open the bookmark manager", phrases=[r"(?:open |show )?(?:the )?bookmarks? manager", r"(?:show |open )(?:all |my )?bookmarks"], steps="ctrl+shift+o", say="Here are your bookmarks.", anywhere=True),
        dict(id="copy_link", desc="copy the current page's link", phrases=[r"copy (?:the |this )?(?:page )?(?:link|url|address)"], steps="ctrl+l | wait 0.15 | ctrl+c | wait 0.1 | esc", say="Link copied.", anywhere=True),
        dict(id="go_to", desc="open a website or address in the current tab", phrases=[r"go to (?P<arg>[\w\-]+(?:\.[\w\-]+)+(?:/\S*)?)", r"(?:open|visit) (?P<arg>[\w\-]+\.(?:com|org|net|in|io|dev|co|ai)\S*) (?:here|in this tab)"], steps="ctrl+l | wait 0.15 | type {arg} | enter", say="Opening {arg}."),
        dict(id="search_here", desc="search the web from the address bar", phrases=[r"search (?:here |in this tab )?for (?P<arg>.+) here", r"(?:search|google) (?P<arg>.+) in (?:this|the current) tab"], steps="ctrl+l | wait 0.15 | type {arg} | enter", say="Searching {arg}."),
        dict(id="find", desc="find text on the page", phrases=[r"find (?P<arg>.+) on (?:this |the )?page", r"search (?:this |the )?page for (?P<arg>.+)"], steps="ctrl+f | wait 0.3 | type {arg} | enter", say="Looking for {arg}."),
        dict(id="reload", desc="reload the page", phrases=[r"reload(?: (?:this|the) page)?", r"refresh(?: (?:this|the) page)?", r"hard refresh"], steps="f5", say="Reloaded."),
        dict(id="back", desc="go back a page", phrases=[r"go back", r"back", r"previous page"], steps="alt+left", say="Back."),
        dict(id="forward", desc="go forward a page", phrases=[r"go forward", r"forward", r"next page"], steps="alt+right", say="Forward."),
        dict(id="home", desc="go to the home page", phrases=[r"go (?:to )?home(?: page)?", r"home page"], steps="alt+home", say="Home."),
        dict(id="print_page", desc="print the page", phrases=[r"print (?:this |the )?page"], steps="ctrl+p", say="Print dialog open.", anywhere=True),
        dict(id="zoom_in", desc="zoom in", phrases=[r"zoom in", r"make (?:it|text) bigger"], steps="ctrl+=", say="Zoomed in."),
        dict(id="zoom_out", desc="zoom out", phrases=[r"zoom out", r"make (?:it|text) smaller"], steps="ctrl+-", say="Zoomed out."),
        dict(id="reset_zoom", desc="reset zoom", phrases=[r"reset zoom", r"normal (?:size|zoom)"], steps="ctrl+0", say="Zoom reset."),
        dict(id="full_screen", desc="full screen", phrases=[r"(?:go |make it )?full ?screen", r"exit full ?screen"], steps="f11", say="Done."),
        dict(id="read_mode", desc="scroll to the top of the page", phrases=[r"(?:go to )?(?:the )?top of (?:the )?page"], steps="home", say="Top of the page."),
        # browser pages
        dict(id="history", desc="open history", phrases=[r"(?:open |show )?(?:my |browser )?history"], steps="ctrl+h", say="Here's your history.", anywhere=True),
        dict(id="downloads", desc="open the downloads page", phrases=[r"(?:open |show )?(?:my |browser )?downloads(?: page)?"], steps="ctrl+j", say="Here are your downloads.", anywhere=True),
        dict(id="clear_data", desc="open clear browsing data", phrases=[r"clear (?:my |the )?(?:browsing )?(?:data|history|cache|cookies)"], steps="ctrl+shift+delete", say="Choose what to clear, then press Clear data.", anywhere=True),
        dict(id="extensions", desc="open the extensions page", phrases=[r"(?:open |show )?(?:my |the )?extensions(?: page)?", r"manage extensions"], steps=f"ctrl+t | wait 0.3 | url {scheme}://extensions", say="Here are your extensions.", anywhere=True),
        dict(id="list_extensions", desc="say which extensions are installed", phrases=[r"(?:list|what are) (?:my |the )?(?:installed )?extensions", r"which extensions (?:do i have|are installed)"], steps="call list_extensions", say="", anywhere=True, needs_window=False),
        dict(id="remove_extension", desc="remove (uninstall) an extension by name", phrases=[r"(?:remove|uninstall|delete) (?:the )?(?P<arg>.+?) extension", r"(?:remove|uninstall|delete) (?:the )?extension (?P<arg>.+)"], steps="call remove_extension", say="", anywhere=True),
        dict(id="settings", desc="open browser settings", phrases=[r"(?:open )?(?:browser )?settings"], steps=f"ctrl+t | wait 0.3 | url {scheme}://settings", say="Settings open."),
        dict(id="passwords", desc="open saved passwords", phrases=[r"(?:open |show )?(?:my )?(?:saved )?passwords"], steps=f"ctrl+t | wait 0.3 | url {scheme}://password-manager/passwords", say="Here's the password manager.", anywhere=True),
        dict(id="task_manager", desc="open the browser task manager", phrases=[r"(?:browser|chrome|edge|tab) task manager"], steps="shift+esc", say="Browser task manager.", anywhere=True),
        dict(id="dev_tools", desc="open developer tools", phrases=[r"(?:open )?(?:dev|developer) tools", r"inspect (?:this |the )?page"], steps="f12", say="Developer tools."),
        dict(id="view_source", desc="view page source", phrases=[r"view (?:page )?source", r"show (?:the )?source code"], steps="ctrl+u", say="Page source."),
    ]


BROWSERS = [
    dict(id="chrome", name="Google Chrome", aliases=["google chrome", "chrome"], processes=["chrome.exe"],
         install_names=["Google Chrome"], user_data=r"Google\Chrome\User Data", scheme="chrome"),
    dict(id="edge", name="Microsoft Edge", aliases=["microsoft edge", "edge"], processes=["msedge.exe"],
         install_names=["Microsoft Edge"], user_data=r"Microsoft\Edge\User Data", scheme="edge"),
    dict(id="brave", name="Brave", aliases=["brave browser", "brave"], processes=["brave.exe"],
         install_names=["Brave"], user_data=r"BraveSoftware\Brave-Browser\User Data", scheme="brave"),
]

PACKS: list[dict] = [dict(b, family="browser", commands=browser_commands(b["scheme"])) for b in BROWSERS]

PACKS += [
    dict(id="youtube", name="YouTube", aliases=[], processes=["chrome.exe", "msedge.exe", "brave.exe", "firefox.exe"],
         title_contains="YouTube", install_names=[], commands=[
            dict(id="play_pause", desc="play or pause the video", phrases=[r"(?:pause|play|resume)(?: the)?(?: video)?"], steps="k", say="Done."),
            dict(id="skip_forward", desc="skip forward 10 seconds", phrases=[r"(?:skip|go|jump) (?:ahead|forward)(?: 10 seconds)?", r"forward 10 seconds"], steps="l", say="Skipped ahead.", anywhere=True),
            dict(id="skip_back", desc="go back 10 seconds", phrases=[r"(?:skip|go|jump) back(?: 10 seconds)?", r"rewind"], steps="j", say="Went back.", anywhere=True),
            dict(id="full_screen", desc="full screen", phrases=[r"(?:go |make it |video )?full ?screen", r"exit full ?screen"], steps="f", say="Done.", anywhere=True),
            dict(id="theater", desc="theater mode", phrases=[r"theat(?:er|re) mode"], steps="t", say="Theater mode.", anywhere=True),
            dict(id="mute", desc="mute or unmute the video", phrases=[r"mute (?:the )?video", r"unmute (?:the )?video"], steps="m", say="Done.", anywhere=True),
            dict(id="captions", desc="turn captions on or off", phrases=[r"(?:turn (?:on|off) )?(?:captions|subtitles)(?: on| off)?"], steps="c", say="Captions toggled.", anywhere=True),
            dict(id="next_video", desc="next video", phrases=[r"next video", r"skip (?:this )?video"], steps="shift+n", say="Next video.", anywhere=True),
            dict(id="faster", desc="speed up", phrases=[r"(?:speed up|faster|increase (?:the )?speed)(?: the video)?"], steps="shift+.", say="Faster.", anywhere=True),
            dict(id="slower", desc="slow down", phrases=[r"(?:slow down|slower|decrease (?:the )?speed)(?: the video)?"], steps="shift+,", say="Slower.", anywhere=True),
            dict(id="restart", desc="restart the video from the beginning", phrases=[r"(?:restart|replay) (?:the )?video", r"start (?:the video )?from (?:the )?beginning"], steps="0", say="From the start.", anywhere=True),
            dict(id="miniplayer", desc="miniplayer", phrases=[r"mini ?player"], steps="i", say="Miniplayer.", anywhere=True),
         ]),
    dict(id="explorer", name="File Explorer", aliases=["file explorer", "explorer"], processes=["explorer.exe"],
         title_contains="", install_names=[], window_class="CabinetWClass", commands=[
            dict(id="new_folder", desc="create a new folder here", phrases=[r"(?:create |make )?(?:a )?new folder"], steps="ctrl+shift+n", say="New folder created. Say its name with: type, then press enter."),
            dict(id="rename", desc="rename the selected file", phrases=[r"rename(?: (?:this|it|the file|that))?"], steps="f2", say="Type the new name."),
            dict(id="go_up", desc="go to the parent folder", phrases=[r"(?:go )?up(?: one level| a folder)?", r"parent folder"], steps="alt+up", say="Up one folder."),
            dict(id="back", desc="go back", phrases=[r"go back", r"back"], steps="alt+left", say="Back."),
            dict(id="search", desc="search in this folder", phrases=[r"search (?:this folder |here )?for (?P<arg>.+)"], steps="ctrl+e | wait 0.3 | type {arg} | enter", say="Searching for {arg}."),
            dict(id="properties", desc="show properties of the selected item", phrases=[r"(?:show )?properties"], steps="alt+enter", say="Properties."),
            dict(id="details_view", desc="details view", phrases=[r"details view", r"show details"], steps="ctrl+shift+6", say="Details view."),
            dict(id="large_icons", desc="large icons view", phrases=[r"(?:large|big) icons(?: view)?"], steps="ctrl+shift+2", say="Large icons."),
            dict(id="show_hidden", desc="show hidden files", phrases=[r"show hidden (?:files|items)"], steps="call explorer_hidden_on", say="", anywhere=True, needs_window=False),
            dict(id="hide_hidden", desc="hide hidden files", phrases=[r"hide hidden (?:files|items)"], steps="call explorer_hidden_off", say="", anywhere=True, needs_window=False),
            dict(id="show_extensions", desc="show file extensions", phrases=[r"show (?:file )?extensions"], steps="call explorer_ext_on", say="", anywhere=True, needs_window=False),
            dict(id="hide_extensions", desc="hide file extensions", phrases=[r"hide (?:file )?extensions"], steps="call explorer_ext_off", say="", anywhere=True, needs_window=False),
            dict(id="new_window", desc="new Explorer window", phrases=[r"new window"], steps="ctrl+n", say="New window."),
            dict(id="new_tab", desc="new Explorer tab", phrases=[r"new tab"], steps="ctrl+t", say="New tab."),
            dict(id="delete", desc="move the selected files to the Recycle Bin", phrases=[r"delete (?:this|these|it|the selected(?: files?)?|selected files?)"], steps="delete", say="Moved to the Recycle Bin.", confirm="Move the selected files to the Recycle Bin?"),
         ]),
    dict(id="vscode", name="Visual Studio Code", aliases=["vs code", "visual studio code", "vscode"], processes=["code.exe"],
         install_names=["Visual Studio Code"], commands=[
            dict(id="command_palette", desc="open the command palette", phrases=[r"(?:open )?(?:the )?command palette"], steps="ctrl+shift+p", say="Command palette."),
            dict(id="open_file", desc="quick-open a file by name", phrases=[r"(?:open|go to) file (?P<arg>.+)"], steps="ctrl+p | wait 0.4 | type {arg} | wait 0.4 | enter", say="Opening {arg}."),
            dict(id="terminal", desc="show or hide the terminal", phrases=[r"(?:open |show |toggle |hide )?(?:the )?terminal"], steps="ctrl+`", say="Terminal toggled."),
            dict(id="new_terminal", desc="new terminal", phrases=[r"new terminal"], steps="ctrl+shift+`", say="New terminal."),
            dict(id="sidebar", desc="show or hide the sidebar", phrases=[r"(?:toggle |hide |show )?(?:the )?side ?bar"], steps="ctrl+b", say="Sidebar toggled."),
            dict(id="format", desc="format the document", phrases=[r"format (?:the |this )?(?:document|file|code)"], steps="shift+alt+f", say="Formatted."),
            dict(id="comment", desc="comment or uncomment the selected lines", phrases=[r"(?:un)?comment (?:this |the )?(?:line|lines|code|selection)"], steps="ctrl+/", say="Done."),
            dict(id="save_all", desc="save all files", phrases=[r"save all(?: files)?"], steps="ctrl+k | s", say="Saved everything."),
            dict(id="split", desc="split the editor", phrases=[r"split (?:the )?editor"], steps="ctrl+\\", say="Split."),
            dict(id="go_to_line", desc="go to a line number", phrases=[r"go to line (?P<arg>\d+)"], steps="ctrl+g | wait 0.3 | type {arg} | enter", say="Line {arg}."),
            dict(id="find_in_files", desc="search in all files", phrases=[r"search (?:all files|project|workspace) for (?P<arg>.+)"], steps="ctrl+shift+f | wait 0.3 | type {arg}", say="Searching {arg}."),
            dict(id="run", desc="run / start debugging", phrases=[r"run (?:the )?(?:code|program|file)", r"start debugging"], steps="f5", say="Running."),
            dict(id="zen_mode", desc="zen mode", phrases=[r"zen mode"], steps="ctrl+k | z", say="Zen mode toggled."),
            dict(id="close_editor", desc="close the current editor tab", phrases=[r"close (?:this |the )?(?:file|editor|tab)"], steps="ctrl+w", say="Closed."),
            dict(id="new_file", desc="new file", phrases=[r"new file"], steps="ctrl+n", say="New file."),
         ]),
    dict(id="word", name="Microsoft Word", aliases=["microsoft word", "ms word", "word"], processes=["winword.exe"],
         install_names=["Word"], commands=[
            dict(id="bold", desc="bold", phrases=[r"(?:make (?:it|this|that) )?bold"], steps="ctrl+b", say="Bold."),
            dict(id="italic", desc="italic", phrases=[r"(?:make (?:it|this|that) )?italics?"], steps="ctrl+i", say="Italic."),
            dict(id="underline", desc="underline", phrases=[r"underline(?: (?:it|this|that))?"], steps="ctrl+u", say="Underlined."),
            dict(id="center", desc="center align", phrases=[r"(?:align )?cent(?:er|re)(?: align)?(?: (?:it|this|text))?"], steps="ctrl+e", say="Centered."),
            dict(id="left", desc="left align", phrases=[r"(?:align )?left(?: align)?"], steps="ctrl+l", say="Left aligned."),
            dict(id="right", desc="right align", phrases=[r"(?:align )?right(?: align)?"], steps="ctrl+r", say="Right aligned."),
            dict(id="justify", desc="justify", phrases=[r"justify(?: (?:it|this|text))?"], steps="ctrl+j", say="Justified."),
            dict(id="bigger", desc="bigger font", phrases=[r"(?:bigger|larger|increase) (?:the )?(?:font|text)(?: size)?", r"make (?:the )?(?:font|text) bigger"], steps="ctrl+shift+.", say="Bigger."),
            dict(id="smaller", desc="smaller font", phrases=[r"(?:smaller|decrease) (?:the )?(?:font|text)(?: size)?", r"make (?:the )?(?:font|text) smaller"], steps="ctrl+shift+,", say="Smaller."),
            dict(id="heading1", desc="heading 1", phrases=[r"(?:make (?:it|this) )?(?:a )?heading(?: one| 1)?"], steps="ctrl+alt+1", say="Heading."),
            dict(id="bullets", desc="bulleted list", phrases=[r"(?:bullet(?:s|ed)?(?: list| points)?)"], steps="ctrl+shift+l", say="Bullets."),
            dict(id="page_break", desc="insert page break", phrases=[r"(?:insert |add )?(?:a )?page break", r"new page"], steps="ctrl+enter", say="New page."),
            dict(id="word_count", desc="word count", phrases=[r"word count", r"how many words"], steps="ctrl+shift+g", say="Here's the word count."),
            dict(id="spelling", desc="check spelling", phrases=[r"(?:check )?spelling(?: and grammar)?", r"spell check"], steps="f7", say="Checking spelling."),
            dict(id="save_as", desc="save as", phrases=[r"save as"], steps="f12", say="Save as."),
            dict(id="new_document", desc="new document", phrases=[r"new (?:blank )?document"], steps="ctrl+n", say="New document."),
         ]),
    dict(id="excel", name="Microsoft Excel", aliases=["microsoft excel", "excel"], processes=["excel.exe"],
         install_names=["Excel"], commands=[
            dict(id="autosum", desc="sum the column (AutoSum)", phrases=[r"(?:auto ?sum|sum (?:this |the )?(?:column|row|cells)|total (?:this|it))"], steps="alt+= | enter", say="Summed."),
            dict(id="new_sheet", desc="new sheet", phrases=[r"(?:add |insert )?(?:a )?new (?:work)?sheet"], steps="shift+f11", say="New sheet."),
            dict(id="filter", desc="toggle filters", phrases=[r"(?:add |turn on |toggle |remove )?filters?"], steps="ctrl+shift+l", say="Filters toggled."),
            dict(id="insert_row", desc="insert a row", phrases=[r"insert (?:a )?row"], steps="shift+space | ctrl+shift+=", say="Row inserted."),
            dict(id="delete_row", desc="delete this row", phrases=[r"delete (?:this |the )?row"], steps="shift+space | ctrl+-", say="Row deleted."),
            dict(id="today", desc="insert today's date", phrases=[r"(?:insert |type )?today'?s date"], steps="ctrl+; | enter", say="Date added."),
            dict(id="format_cells", desc="format cells", phrases=[r"format (?:the )?cells?"], steps="ctrl+1", say="Format cells."),
            dict(id="bold", desc="bold", phrases=[r"bold"], steps="ctrl+b", say="Bold."),
            dict(id="chart", desc="insert a chart", phrases=[r"(?:make|create|insert) (?:a )?chart"], steps="alt+f1", say="Chart inserted."),
            dict(id="next_sheet", desc="next sheet", phrases=[r"next sheet"], steps="ctrl+pagedown", say="Next sheet."),
            dict(id="previous_sheet", desc="previous sheet", phrases=[r"previous sheet"], steps="ctrl+pageup", say="Previous sheet."),
         ]),
    dict(id="powerpoint", name="Microsoft PowerPoint", aliases=["powerpoint", "power point", "ppt"], processes=["powerpnt.exe"],
         install_names=["PowerPoint"], commands=[
            dict(id="start", desc="start the slideshow", phrases=[r"(?:start|begin|play) (?:the )?(?:slide ?show|presentation)"], steps="f5", say="", anywhere=True),
            dict(id="start_here", desc="start from the current slide", phrases=[r"(?:start|present) from (?:this|the current) slide"], steps="shift+f5", say="", anywhere=True),
            dict(id="new_slide", desc="new slide", phrases=[r"(?:add |insert )?(?:a )?new slide"], steps="ctrl+m", say="New slide."),
            dict(id="next_slide", desc="next slide (editing view)", phrases=[r"next slide"], steps="pagedown", say=""),
            dict(id="previous_slide", desc="previous slide (editing view)", phrases=[r"previous slide"], steps="pageup", say=""),
         ]),
    # Only active while a slideshow is actually running
    dict(id="slideshow", name="PowerPoint Slide Show", aliases=[], processes=["powerpnt.exe"],
         title_contains="Slide Show", install_names=["PowerPoint"], commands=[
            dict(id="next", desc="next slide", phrases=[r"next(?: slide)?"], steps="right", say="", anywhere=True),
            dict(id="previous", desc="previous slide", phrases=[r"previous(?: slide)?", r"go back(?: a slide)?"], steps="left", say="", anywhere=True),
            dict(id="end", desc="end the slideshow", phrases=[r"(?:end|stop|exit) (?:the )?(?:slide ?show|presentation)"], steps="esc", say="Slideshow ended.", anywhere=True),
            dict(id="black", desc="black screen", phrases=[r"black (?:out )?(?:the )?screen", r"blank (?:the )?screen"], steps="b", say="", anywhere=True),
         ]),
    dict(id="spotify", name="Spotify", aliases=["spotify"], processes=["spotify.exe"], install_names=["Spotify"], commands=[
            dict(id="like", desc="like / save the current song", phrases=[r"(?:like|love|save) (?:this |the )?(?:song|track)", r"add (?:this )?(?:song )?to (?:my )?(?:liked songs|favorites)"], steps="alt+shift+b", say="Saved to your Liked Songs.", anywhere=True),
            dict(id="shuffle", desc="toggle shuffle", phrases=[r"(?:turn (?:on|off) )?shuffle(?: on| off)?"], steps="ctrl+s", say="Shuffle toggled.", anywhere=True),
            dict(id="repeat", desc="toggle repeat", phrases=[r"(?:turn (?:on|off) )?repeat(?: on| off)?"], steps="ctrl+r", say="Repeat toggled.", anywhere=True),
            dict(id="search", desc="search Spotify", phrases=[r"search (?:spotify )?for (?P<arg>.+)", r"find (?P<arg>.+) on spotify"], steps="ctrl+k | wait 0.5 | type {arg} | wait 1.2 | enter", say="Searching {arg}.", anywhere=True),
            dict(id="volume_up", desc="Spotify volume up", phrases=[r"(?:spotify )?volume up"], steps="ctrl+up", say="Louder."),
            dict(id="volume_down", desc="Spotify volume down", phrases=[r"(?:spotify )?volume down"], steps="ctrl+down", say="Quieter."),
         ]),
    dict(id="vlc", name="VLC", aliases=["vlc", "vlc player"], processes=["vlc.exe"], install_names=["VLC media player"], commands=[
            dict(id="play_pause", desc="play or pause", phrases=[r"(?:play|pause|resume)(?: the)?(?: video| movie)?"], steps="space", say=""),
            dict(id="full_screen", desc="full screen", phrases=[r"(?:go )?full ?screen", r"exit full ?screen"], steps="f", say="", anywhere=True),
            dict(id="forward", desc="jump forward 10 seconds", phrases=[r"(?:skip|jump|go) (?:ahead|forward)"], steps="shift+right", say="", anywhere=True),
            dict(id="back", desc="jump back 10 seconds", phrases=[r"(?:skip|jump|go) back", r"rewind"], steps="shift+left", say="", anywhere=True),
            dict(id="faster", desc="faster", phrases=[r"faster", r"speed up"], steps="]", say="Faster.", anywhere=True),
            dict(id="slower", desc="slower", phrases=[r"slower", r"slow down"], steps="[", say="Slower.", anywhere=True),
            dict(id="subtitles", desc="cycle subtitles", phrases=[r"(?:change |next |toggle )?subtitles?"], steps="v", say="Subtitles.", anywhere=True),
            dict(id="snapshot", desc="take a video snapshot", phrases=[r"(?:take a )?(?:video )?snapshot"], steps="shift+s", say="Snapshot saved.", anywhere=True),
         ]),
    dict(id="teams", name="Microsoft Teams", aliases=["teams", "microsoft teams"], processes=["ms-teams.exe", "teams.exe"],
         install_names=["Microsoft Teams"], commands=[
            dict(id="mute", desc="mute or unmute yourself in the meeting", phrases=[r"(?:mute|unmute) (?:me|myself|my mic(?:rophone)?)"], steps="ctrl+shift+m", say="Toggled your mic.", anywhere=True),
            dict(id="camera", desc="turn your camera on or off", phrases=[r"(?:turn (?:on|off) |toggle |start |stop )(?:my )?camera(?: on| off)?", r"(?:my )?camera (?:on|off)"], steps="ctrl+shift+o", say="Toggled your camera.", anywhere=True),
            dict(id="raise_hand", desc="raise or lower your hand", phrases=[r"(?:raise|lower) (?:my )?hand"], steps="ctrl+shift+k", say="Done.", anywhere=True),
            dict(id="leave", desc="leave the meeting", phrases=[r"(?:leave|end|exit) (?:the )?(?:meeting|call)"], steps="ctrl+shift+h", say="Left the meeting.", anywhere=True, confirm="Leave the meeting?"),
         ]),
    dict(id="zoom", name="Zoom", aliases=["zoom"], processes=["zoom.exe"], install_names=["Zoom", "Zoom Workplace"], commands=[
            dict(id="mute", desc="mute or unmute yourself", phrases=[r"(?:mute|unmute) (?:me|myself|my mic(?:rophone)?)"], steps="alt+a", say="Toggled your mic.", anywhere=True),
            dict(id="camera", desc="camera on/off", phrases=[r"(?:turn (?:on|off) |toggle |start |stop )(?:my )?camera(?: on| off)?", r"(?:my )?camera (?:on|off)"], steps="alt+v", say="Toggled your camera.", anywhere=True),
            dict(id="raise_hand", desc="raise or lower your hand", phrases=[r"(?:raise|lower) (?:my )?hand"], steps="alt+y", say="Done.", anywhere=True),
            dict(id="share", desc="share your screen", phrases=[r"share (?:my )?screen"], steps="alt+s", say="Pick what to share.", anywhere=True),
            dict(id="leave", desc="leave the meeting", phrases=[r"(?:leave|end|exit) (?:the )?(?:meeting|call)"], steps="alt+q", say="Choose leave to confirm.", anywhere=True),
         ]),
    dict(id="notepad", name="Notepad", aliases=["notepad"], processes=["notepad.exe"], install_names=["Notepad"], commands=[
            dict(id="new_tab", desc="new tab", phrases=[r"new tab"], steps="ctrl+t", say="New tab."),
            dict(id="close_tab", desc="close tab", phrases=[r"close (?:this |the )?tab"], steps="ctrl+w", say="Closed."),
            dict(id="time_date", desc="insert the time and date", phrases=[r"(?:insert |add )?(?:the )?(?:time and date|date and time|timestamp)"], steps="f5", say="Added."),
            dict(id="save_as", desc="save as", phrases=[r"save as"], steps="ctrl+shift+s", say="Save as."),
         ]),
]
