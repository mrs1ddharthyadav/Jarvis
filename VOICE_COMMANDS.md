# Voice commands

Say **"Hey Jarvis"** or press **Ctrl+Alt+Space**, wait for the beep, then speak.
"Please", "can you" and "Jarvis" at the start are fine, e.g. *"Jarvis, can you open Chrome please"*.

Everything here works without Claude. Items marked 🌐 need internet. With Claude (online + credits) you can also talk freely, like *"make it quieter and open my downloads"*, or ask any question.

## Inside your apps (skill packs)
Jarvis knows which app is in front and runs that app's commands. Many also work while you're in another app: Jarvis brings the right window forward first. You can also name the app: *"new tab in edge"*, *"bookmark this tab in chrome"*.

**Chrome / Edge / Brave**
- bookmark this tab / bookmark all tabs / show my bookmarks
- hide bookmarks / show bookmarks bar *(checks whether it's already hidden or showing)*
- download this page / save this page *(saves straight to Downloads)*
- switch to the wikipedia tab / go to tab 3 / second tab / last tab / next tab / previous tab
- new tab / close tab / reopen closed tab / duplicate tab / open incognito
- copy the link / go to github.com / find pricing on this page
- list my extensions / remove the grammarly extension *(asks first)* / open extensions
- history / downloads / clear browsing data / passwords / browser settings / dev tools

**YouTube** *(while a YouTube tab is in front)*
- pause / play / skip ahead / go back / full screen / theater mode / captions / next video / speed up / slow down

**File Explorer**
- new folder / rename / go up / search for invoice / properties / details view / large icons
- show hidden files / hide hidden files / show file extensions / hide file extensions

**VS Code**
- command palette / open file main.py / terminal / new terminal / side bar / format document
- comment this line / save all / go to line 42 / search project for todo / run the code / zen mode

**Word**
- bold / italic / underline / center / justify / bigger font / heading / bullets / page break / word count / check spelling

**Excel**
- autosum / new sheet / filter / insert row / delete row / today's date / make a chart / next sheet

**PowerPoint**
- start the slideshow / next / previous / black screen / end the slideshow / new slide

**Spotify**: like this song / shuffle / repeat / search for lofi
**VLC**: play / pause / full screen / skip ahead / faster / subtitles / snapshot
**Teams / Zoom**: mute myself / turn off my camera / raise my hand / share my screen / leave the meeting

## Any app at all
- what can I click *(reads the buttons, menus and tabs of the front window)*
- click save / click file / click the settings button
- switch to chrome / go to excel / bring up notepad
- list open windows / list my installed apps / do I have photoshop installed
- learn photoshop *(with Claude: builds a new skill pack for any installed app, then it works offline)*

## Apps & websites
- open chrome / open notepad / open calculator / open vs code / open spotify / open whatsapp
- open *(any app in your Start Menu)*
- close chrome / close notepad / quit spotify
- 🌐 open youtube / open gmail / open github / open instagram / open chatgpt / open netflix
- 🌐 open github.com / open amazon website

## Windows
- show desktop / minimize all windows
- minimize / maximize / minimize this window
- snap left / snap right / move window to the right
- switch window / alt tab / show all windows
- close this window / close it
- full screen / new window

## Keyboard & editing
- copy / paste / cut / undo / redo / select all
- save / save the file / print
- find on page
- press enter / press escape / press space / press backspace
- press ctrl shift escape *(any key combination)*
- delete that

## Browser tabs & pages
- new tab / close tab / reopen closed tab
- next tab / previous tab
- refresh / reload the page
- go back / go forward
- zoom in / zoom out / reset zoom

## Scrolling
- scroll down / scroll up
- scroll down a lot / scroll up a little
- page down / page up
- go to the top / go to the bottom

## Typing by voice (dictation)
- start dictation → click where the text should go, then just talk
  - say "comma", "full stop", "question mark", "new line", "new paragraph" for punctuation
  - "delete that" undoes the last sentence
  - "stop dictation" ends it
- type hello how are you *(types one line)*

## Reading text aloud
- read this out loud *(reads the text you've selected)*
- read my clipboard

## Folders & files
- open downloads / open documents / open desktop / open pictures / open music / open videos
- open my latest download
- find file resume / open the file called budget / search my files for invoice
- open recycle bin / empty the recycle bin *(asks to confirm)*

## Windows features
- start menu / windows search / notifications / quick settings
- emoji panel / clipboard history
- snip the screen / take a screenshot
- project screen / extend screen
- wifi settings / bluetooth settings / display settings / sound settings / battery settings / update settings

## Wi-Fi, Bluetooth, theme
- turn on wifi / turn off wifi / is wifi on
- turn on bluetooth / turn off bluetooth *(asks first: it would disconnect your headset mic)*
- dark mode / light mode

## Volume, media & screen
- volume 50 / set volume to 30 percent / volume max
- volume up / volume down / louder / quieter / mute / unmute
- pause / play / next song / previous song
- brightness 70 / increase brightness / decrease brightness

## Info
- what time is it / what's the date
- battery / system status / how is my PC doing
- how much disk space / how long has my laptop been on / what's my IP
- 🌐 weather / weather in Delhi

## Timers, reminders & alarms
- set a timer for 5 minutes / 10 minute timer
- remind me in 20 minutes to drink water
- remind me to call mom in 2 hours
- set alarm for 7 30 am / wake me up at 6 pm *(the assistant must be running)*

## Notes
- take a note buy milk / note that the meeting is at 4 / remember to call mom
- read my notes

## Maths
- what is 25 times 4 / what's 144 divided by 12
- calculate 15 percent of 200
- what is the square root of 81 / what's 2 to the power of 10

## Knowledge
- 🌐 who is APJ Abdul Kalam / what is a black hole / tell me about Taj Mahal *(Wikipedia)*
- 🌐 define serendipity / meaning of curious / what does ephemeral mean
- 🌐 search for python tutorials / play believer on youtube

## Fix my PC
Each of these asks "are you sure?" first. Items marked 🔒 need admin (start with `run_admin.bat`).
- fix internet / flush dns *(renews your IP too when running as admin)*
- 🔒 restart wifi adapter
- clean temp files / free up space
- kill frozen apps *(force-closes apps that are Not Responding)*
- restart taskbar / fix start menu *(restarts Windows Explorer)*
- 🔒 restart audio / fix sound
- power saver mode / balanced mode / high performance mode
- show commands *(opens this list in Notepad)*

## Power
- lock / lock the screen
- sleep *(asks to confirm)*
- shut down / restart *(asks to confirm, waits 15 seconds)*
- cancel shutdown

## Fun & chat
- tell me a joke / flip a coin / roll a dice
- say good morning everyone
- hello / thank you / help / what can you do
- goodbye / exit *(stops the assistant)*

## Tips
- Speak right after the beep. It stops listening once you pause for 1 second.
- Keyboard and window commands act on the window that's in front. Click it first.
- To check your mic, run `.\run.bat --mic-test` and talk. You should see SPEECH appear.
