# Windows test, about 5 minutes

This checks that a pet can live on a Windows 11 desktop. It isn't the real app yet.

**Start**
1. Unzip `PetTest-Windows.zip` into a new folder.
2. Open Notepad and make it a medium-sized window in the middle of the screen, not full screen.
3. Double-click `PetTest.exe`. If Windows says it protected your PC, choose **More info**, then **Run anyway**. The warning appears because the test isn't signed.

**Check each one and note yes or no**

| # | Do this | It should |
|---|---|---|
| 1 | Look at Notepad | A grey cat stands on its top edge, with no black or white square around it |
| 2 | Type in Notepad while the cat is there | Typing keeps working |
| 3 | Click just beside the cat's head, on whatever is behind it | The click reaches the thing behind |
| 4 | Drag the cat with the left button | It follows the pointer, and goes back to a window when you let go |
| 5 | Drag Notepad around quickly | The cat stays on it |
| 6 | Right-click the cat, choose **Walk** | It walks along the edge and turns round |
| 7 | With two screens: drag Notepad to the other one | The cat follows and stays the same size |
| 8 | Open Task Manager, find PetTest while the cat walks | Processor use is about 1% or less |

**Finish:** right-click the cat and choose **Quit**. Then delete the folder.

Send back the numbers that were a "no", and a photo or screenshot if something looked odd.
