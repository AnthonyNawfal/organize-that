# organize-that
A command-line tool that organizes your Downloads folder

## Why I made organize-that
I am not a very creative guy at the end of the day, so after I finished the tutorial project I was wondering - what else can I do? So, I found a problem that I personally had and tried to fix that

Everyone who knows me knows that I try to be a very organized guy. I plan out my day every day without fail, I made a personalized online agenda, I vacuum my room almost every day; the whole nine yards. So when I opened my file folder and saw how disorganized it was I thought - 'this could be my next project' - and that's how organize-that was born.

## How to Install it
Installing organize-that isn't a hard thing to do at all, you'll just need to have [uv](https://docs.astral.sh/uv/) and [Git](https://git-scm.com/) installed

Then you will have to put this into your terminal:

```bash
git clone https://github.com/AnthonyNawfal/organize-that.git
cd organize-that
uv sync
```

And lastly, just check if it works with a preview, which moves nothing:

```bash
uv run organize-that --dry-run
```

If the preview looks right, run it for real:

```bash
uv run organize-that
```

## Features 
Organize-that has a bunch of features that I added so whoever was using it had more control when using the code.

Some examples of these would be as follows:

| **Option** | **What it does** |
| --- | ---|
| `--folder` | *organize other things than downloads* |
| `--undo` | *undo the last run* |
| `--dry-run` | *preview without moving* |
| `--verbose` | *show skipped files* |
| `--recheck` | *also check files in `other`* |
| `--yes` | *skip the confirmation prompt* |
| `--init-config` | *create an editable config file* |
| `--list-categories` | *show the current rules* |
| `--deep` | *sort into year subfolders* |
| `--deepen` | *add subfolders to already sorted folders* |

## Configuration
Organize-that has a settings file called configuration that tells organize-that which file types go in which folder. **The program works without one, because of its built-in categories.**

*You can edit this if you want to:*
- sort a file type that currently goes to `Other`
- add your own folder, such as `Fonts` or `3D Models`
- rename a folder like `Images` to `Pictures`
- etc.

**How to edit Configuration**
First you need to create a config file in your home folder:

```bash
uv run organize-that --init-config
```

*For Windows*
```powershell
code $env:USERPROFILE\.organize_that_config.json
```

Open `.organize_that_config.json` and edit it to your liking. Every entry is a folder name followed by the file types that go in it:

```json
{
    "Images": [".png", ".jpg"],
    "Books": [".epub", ".mobi"]
}
```

- Include the dot in each extension
- Separate entries with commas, with none after the last one
- The file replaces all the default categories, so keep the ones you still want

*You can check your changes with*

```bash
uv run organize-that --list-categories
```

## Limitations
**Some limitations of this code are as follows**

- the fact that it's not automated, and you would have to run this code every time you want to organize your files. *I honestly might come back to this project just to fix that but not right now.*
- `--undo` only reverses the last run that moved files

## License
[MIT](LICENSE)


