# AI Watch browser extension (Chrome / Edge)

A small window with one-press AI Watch actions, and a toolbar badge that shows how many things need a look (`!` when something is in the holding area).

1. Start AI Watch:  `python ai_watch.py --ui`
2. Open `chrome://extensions` (or `edge://extensions`), switch on **Developer mode**, choose **Load unpacked** and pick this `extension` folder.
3. Pin **AI Watch** to the toolbar.

The extension only talks to AI Watch on this computer (`127.0.0.1:8765`). It has no access to your browsing.
