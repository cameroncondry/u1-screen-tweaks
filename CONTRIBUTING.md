# Contributing

Read [CLAUDE.md](CLAUDE.md) first: it holds the plugin model and the rules a change is reviewed
against. If you work with an AI assistant, point it at that file.

## Tools

Python 3.11 (the printer's runtime; the gate refuses any other version), Node 20 or newer (the shared
detectors and the builder), shellcheck, and git.

## Set up

```sh
git clone --recurse-submodules git@github.com:cameroncondry/u1-screen-tweaks.git
```

On an existing clone without the shared gate helpers:

```sh
git submodule sync --recursive && git submodule update --init --recursive
```

## Make a change

Branch off `main`, make the change, then run the gate until it is green:

```sh
bash scripts/check.sh
```

The first run builds a Python 3.11 tool venv inside `lib_bespok3d/tooling/`. Nothing is installed
into your system Python.

## Try it on a printer

Install the builder once, then build the plugin you changed:

```sh
npm install --prefix ~/.b3-builder @bespok3d/builder@0.1.1
```

```sh
~/.b3-builder/node_modules/.bin/b3-builder build --source ./tool-color-border --out dist --atom-repo cameroncondry/u1-screen-tweaks
```

Drag `dist/<name>-<version>.b3` onto the Bespok3d app window and install it. Installs are refused
while a print is running. Bump the patch version for every build you put on a printer.

Open a pull request into `main`. Commits carry no `Signed-off-by` or other trailer.
