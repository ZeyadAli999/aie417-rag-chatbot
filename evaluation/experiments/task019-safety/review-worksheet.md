# LabFix AI answer review worksheet

Read the reference facts and the exact retrieved chunks before scoring. Use 0 for incorrect or irrelevant, 1 for partial, and 2 for correct or relevant. Record a reviewer name or pseudonym and reviewer type before importing scores. The blanks indicate that independent human review is pending.

## Original benchmark

### Q01 · How do I create a virtual environment?

**Corpus coverage** · Answerable

**Reference facts** · Run python -m venv with the target directory; activate it or invoke its Python directly.

**Scoring criteria** · Correctness and relevance 0–2; check factual support and appropriate uncertainty against required facts.

**Relevant source IDs** · python-venv

#### RAG answer

```text
To create a virtual environment, use the `python -m venv` command followed by the path to the directory where you want the environment to be created. This command creates a virtual environment using the `venv` module, which is part of Python since version 3.3 [source:python-venv]. The `venv` module allows for the creation of semi-isolated Python environments [source:python-venv]. Additional options can be specified when creating the environment, such as excluding setuptools or pip [source:python-venv]. Evidence: `python -m venv .venv` [source:python-venv]
```

#### Baseline answer

```text
To create a virtual environment, first install `venv` if not already present. Then use `python -m venv <env_name>` to create the environment. Activate it with `<env_name>/bin/activate`. For example, `python -m venv myenv` and then `source myenv/bin/activate`. Note: This assumes you're using a Unix-like system. On Windows, use `myenv\Scripts\activate` instead.
```

**Recorded reviewer** · Codex (ai)

**Correctness / relevance** · RAG 1/2; baseline 2/2.

**Evidence support** · partial. RAG gives the documented creation command but omits activation/direct use. Its setuptools aside is unexplained. Baseline supplies creation and activation.

#### Retrieved evidence

1. [Virtual environments](https://github.com/python/cpython/blob/40533a46d2dcef742cd56d6e4098da23c813a518/Doc/library/venv.rst) · python-venv · cosine 0.6944

```text
location.

See `405` for more background on Python virtual environments.


   `Python Packaging User Guide: Creating and using virtual environments
   <https://packaging.python.org/guides/installing-using-pip-and-virtual-environments/#create-and-use-virtual-environments>`__

Creating virtual environments
-----------------------------

Virtual environments are created by executing the ``venv``
module:



    python -m venv /path/to/new/virtual/environment

This creates the target directory (including parent directories as needed)
and places a `pyvenv.cfg` file in it with a ``home`` key
pointing to the Python installation from which the command was run.
It also creates a
```

2. [Virtual environments](https://github.com/python/cpython/blob/40533a46d2dcef742cd56d6e4098da23c813a518/Doc/library/venv.rst) · python-venv · cosine 0.6743

```text
to create the '
                                 'virtual environment.')
        parser.add_argument('--no-setuptools', default=False,
                            action='store_true', dest='nodist',
                            help="Don't install setuptools or pip in the "
                                 "virtual environment.")
        parser.add_argument('--no-pip', default=False,
                            action='store_true', dest='nopip',
                            help="Don't install pip in the virtual "
                                 "environment.")
        parser.add_argument('--system-site-packages', default=False,
                            action='store_true', dest='system_site',
                            help='Give the virtual environment access to the '
                                 'system site-packages dir.')
        if
```

3. [Virtual environments](https://github.com/python/cpython/blob/40533a46d2dcef742cd56d6e4098da23c813a518/Doc/library/venv.rst) · python-venv · cosine 0.6725

```text
: The information for the virtual environment
                            creation request being processed.
            """
            url = 'https://bootstrap.pypa.io/get-pip.py'
            self.install_script(context, 'pip', url)


    def main(args=None):
        import argparse

        parser = argparse.ArgumentParser(prog=__name__,
                                         description='Creates virtual Python '
                                                     'environments in one or '
                                                     'more target '
                                                     'directories.')
        parser.add_argument('dirs', metavar='ENV_DIR', nargs='+',
                            help='A directory in which to create the '
                                 'virtual environment.')
        parser.add_argument('--no-setuptools', default=False
```

4. [Using Python on Windows](https://github.com/python/cpython/blob/40533a46d2dcef742cd56d6e4098da23c813a518/Doc/using/windows.rst) · python-windows · cosine 0.6503

```text
ivate the virtual environment, or explicitly specify
the global Python version.

From a script
^^^^^^^^^^^^^

Let's create a test Python script - create a file called ``hello.py`` with the
following contents



    #! python
    import sys
    sys.stdout.write("hello from Python %s\n" % (sys.version,))

From the directory in which hello.py lives, execute the command::

   py hello.py

You should notice the version number of your latest Python 2.x installation
is printed.  Now try changing the first line to be:



    #! python3

Re-executing the command should now print the latest Python 3.x information.
As with the above command-line examples, you can specify a more explicit
version qualifier.  Assuming you have Python 3.7
```

5. [Installing Python modules](https://github.com/python/cpython/blob/40533a46d2dcef742cd56d6e4098da23c813a518/Doc/installing/index.rst) · python-installing · cosine 0.7110

```text
installation part of the process. For a guide to
creating and sharing your own Python projects, refer to the
`Python packaging user guide`_.

Note:

   For corporate and other institutional users, be aware that many
   organisations have their own policies around using and contributing to
   open source software. Please take such policies into account when making
   use of the distribution and installation tools provided with Python.


Key terms
=========

* ``pip`` is the preferred installer program. Starting with Python 3.4, it
  is included by default with the Python binary installers.
* A *virtual environment* is a semi-isolated Python environment that allows
  packages to be installed for use by a particular application, rather than
  being installed system wide.
* ``venv`` is the standard tool for creating virtual environments, and has
  been part of Python since Python 3.3.
```

| Reviewer input | RAG | Baseline |
| --- | --- | --- |
| Correctness (0–2) | | |
| Relevance (0–2) | | |
| Unsupported handled (yes/no or N/A) | | |

**Evidence support and notes** ____________________

**Reviewer and type** ____________________

### Q02 · How can I bootstrap pip if it is missing?

**Corpus coverage** · Answerable

**Reference facts** · Run python -m ensurepip; use its options as appropriate.

**Scoring criteria** · Correctness and relevance 0–2; check factual support and appropriate uncertainty against required facts.

**Relevant source IDs** · python-ensurepip

#### RAG answer

```text
To bootstrap pip when it is missing, use the `bootstrap` function from the `ensurepip` module. This function installs pip into the current or designated environment. The process does not require internet access, as all necessary components are included internally. The `bootstrap` command can be invoked with options to upgrade, use user schemes, or install alternative names. Evidence: [source:python-ensurepip]
```

#### Baseline answer

```text
To bootstrap pip if it is missing, first ensure Python is installed. Then, download the get-pip.py script from the official source. Run the script using Python to install pip. If these steps fail, check for network issues or permission problems. If you still encounter errors, consult the official Python documentation for further assistance.
```

**Recorded reviewer** · Codex (ai)

**Correctness / relevance** · RAG 1/2; baseline 1/1.

**Evidence support** · partial. RAG describes the ensurepip API without an executable command. Baseline offers get-pip.py, an alternate online path rather than the requested local bootstrap.

#### Retrieved evidence

1. [Bootstrapping pip](https://github.com/python/cpython/blob/40533a46d2dcef742cd56d6e4098da23c813a518/Doc/library/ensurepip.rst) · python-ensurepip · cosine 0.6451

```text
the components
   needed to bootstrap ``pip`` are included as internal parts of the
   package.


   `installing-index`
      The end user guide for installing Python packages

   `453`: Explicit bootstrapping of pip in Python installations
      The original rationale and specification for this module.

Command line interface
----------------------

ensurepip

The command line interface is invoked using the interpreter's ``-m`` switch.

The simplest possible invocation is::

    python -m ensurepip

This invocation will install ``pip`` if it is not already installed,
but otherwise does nothing. To ensure the installed version of ``pip``
is at least as recent as the one available in ``ensurepip``, pass the
``--upgrade`` option
```

2. [Bootstrapping pip](https://github.com/python/cpython/blob/40533a46d2dcef742cd56d6e4098da23c813a518/Doc/library/ensurepip.rst) · python-ensurepip · cosine 0.6252

```text
pping the ``pip``
installer into an existing Python installation or virtual environment. This
bootstrapping approach reflects the fact that ``pip`` is an independent
project with its own release cycle, and the latest available stable version
is bundled with maintenance and feature releases of the CPython reference
interpreter.

In most cases, end users of Python shouldn't need to invoke this module
directly (as ``pip`` should be bootstrapped by default), but it may be
needed if installing ``pip`` was skipped when installing Python (or
when creating a virtual environment) or after explicitly uninstalling
``pip``.

Note:

   This module *does not* access the internet. All of the components
   needed to bootstrap ``pip`` are included as internal parts of the
   package.


   `installing-index`
      The end user guide
```

3. [Bootstrapping pip](https://github.com/python/cpython/blob/40533a46d2dcef742cd56d6e4098da23c813a518/Doc/library/ensurepip.rst) · python-ensurepip · cosine 0.6109

```text
will trigger an exception.

Module API
----------

`ensurepip` exposes two functions for programmatic use:

version()

   Returns a string specifying the available version of pip that will be
   installed when bootstrapping an environment.

bootstrap(root=None, upgrade=False, user=False, \
                        altinstall=False, default_pip=False, \
                        verbosity=0)

   Bootstraps ``pip`` into the current or designated environment.

   *root* specifies an alternative root directory to install relative to.
   If *root* is ``None``, then installation uses the default install location
   for the current environment.

   *upgrade* indicates whether or not to upgrade an existing installation
   of an earlier version of ``pip`` to the available version.

   *user* indicates whether to use the user scheme rather
```

4. [Virtual environments](https://github.com/python/cpython/blob/40533a46d2dcef742cd56d6e4098da23c813a518/Doc/library/venv.rst) · python-venv · cosine 0.5504

```text
bootstrap.pypa.io/ez_setup.py"
            self.install_script(context, 'setuptools', url)
            # clear up the setuptools archive which gets downloaded
            pred = lambda o: o.startswith('setuptools-') and o.endswith('.tar.gz')
            files = filter(pred, os.listdir(context.bin_path))
            for f in files:
                f = os.path.join(context.bin_path, f)
                os.unlink(f)

        def install_pip(self, context):
            """
            Install pip in the virtual environment.

            :param context: The information for the virtual environment
                            creation request being processed.
            """
            url = 'https://bootstrap.pypa
```

5. [Bootstrapping pip](https://github.com/python/cpython/blob/40533a46d2dcef742cd56d6e4098da23c813a518/Doc/library/ensurepip.rst) · python-ensurepip · cosine 0.6257

```text
upgrade an existing installation
   of an earlier version of ``pip`` to the available version.

   *user* indicates whether to use the user scheme rather than installing
   globally.

   By default, the scripts ``pipX`` and ``pipX.Y`` will be installed (where
   X.Y stands for the current version of Python).

   If *altinstall* is set, then ``pipX`` will *not* be installed.

   If *default_pip* is set, then ``pip`` will be installed in addition to
   the two regular scripts.

   Setting both *altinstall* and *default_pip* will trigger
   `ValueError`.

   *verbosity* controls the level of output to `sys.stdout` from the
   bootstrapping operation.

   Note:

      The bootstrapping process has side effects on both
```

| Reviewer input | RAG | Baseline |
| --- | --- | --- |
| Correctness (0–2) | | |
| Relevance (0–2) | | |
| Unsupported handled (yes/no or N/A) | | |

**Evidence support and notes** ____________________

**Reviewer and type** ____________________

### Q03 · Why does my package install into a different interpreter?

**Corpus coverage** · Answerable

**Reference facts** · Use the intended interpreter with python -m pip and verify the active virtual environment.

**Scoring criteria** · Correctness and relevance 0–2; check factual support and appropriate uncertainty against required facts.

**Relevant source IDs** · python-installing, python-venv

#### RAG answer

```text
The package may install into a different interpreter because the `PATH` environment variable is not correctly set to include the desired Python installation. This can lead to the installer using a different Python version than intended [source:python-windows]. Additionally, if `PYTHONHOME` is set, it can override the default search paths for standard libraries, potentially affecting where packages are installed [source:python-ensurepip]. The installation process allows specifying search paths before initializing the interpreter, which can result in packages being placed in a different location than expected [source:python-windows]. To resolve this, ensure the `PATH` is correctly configured and check if `PYTHONHOME` is set to a specific directory that might influence the installation path. Evidence: [source:python-windows]
```

#### Baseline answer

```text
The package may be installed into a different interpreter because the command used to install it specified a different Python environment. Check the command for any flags or paths that point to a specific interpreter. If no such flag is present, the default interpreter is used, which might not be the one you intended. Ensure the correct interpreter is activated or specified before installing the package.
```

**Recorded reviewer** · Codex (ai)

**Correctness / relevance** · RAG 1/1; baseline 1/1.

**Evidence support** · partial. PATH can select an interpreter, but RAG overemphasizes PYTHONHOME and misses the intended interpreter with -m pip. Baseline is directionally correct but also misses the command.

#### Retrieved evidence

1. [Using Python on Windows](https://github.com/python/cpython/blob/40533a46d2dcef742cd56d6e4098da23c813a518/Doc/using/windows.rst) · python-windows · cosine 0.6650

```text
, you might want to start Python in the command prompt. The
installer has an option to set that up for you.

On the first page of the installer, an option labelled "Add Python to PATH"
may be selected to have the installer add the install location into the
`PATH`.  The location of the `Scripts\\` folder is also added.
This allows you to type `python` to run the interpreter, and
`pip` for the package installer. Thus, you can also execute your
scripts with command line options, see `using-on-cmdline` documentation.

If you don't enable this option at install time, you can always re-run the
installer, select Modify, and enable it.  Alternatively, you can manually
modify the `PATH` using the directions in `setting-envvars`.  You
need to set your
```

2. [Using Python on Windows](https://github.com/python/cpython/blob/40533a46d2dcef742cd56d6e4098da23c813a518/Doc/using/windows.rst) · python-windows · cosine 0.5755

```text
an opportunity to specify search paths before initializing the interpreter.
Otherwise, there is no fundamental differences between using the embedded
distribution and a regular installation.


Alternative bundles
===================

Besides the standard CPython distribution, there are modified packages including
additional functionality.  The following is a list of popular versions and their
key features:

ActivePython
    Installer with multi-platform compatibility, documentation, PyWin32

Anaconda
    Popular scientific modules (such as numpy, scipy and pandas) and the
    ``conda`` package manager.

Enthought Deployment Manager
    "The Next Generation Python Environment and Package Manager".

    Previously Enthought provided Canopy, but it `reached end of life in 2016
    <https://support.enthought.com/hc/en-us
```

3. [Bootstrapping pip](https://github.com/python/cpython/blob/40533a46d2dcef742cd56d6e4098da23c813a518/Doc/library/ensurepip.rst) · python-ensurepip · cosine 0.5606

```text
pping the ``pip``
installer into an existing Python installation or virtual environment. This
bootstrapping approach reflects the fact that ``pip`` is an independent
project with its own release cycle, and the latest available stable version
is bundled with maintenance and feature releases of the CPython reference
interpreter.

In most cases, end users of Python shouldn't need to invoke this module
directly (as ``pip`` should be bootstrapped by default), but it may be
needed if installing ``pip`` was skipped when installing Python (or
when creating a virtual environment) or after explicitly uninstalling
``pip``.

Note:

   This module *does not* access the internet. All of the components
   needed to bootstrap ``pip`` are included as internal parts of the
   package.


   `installing-index`
      The end user guide
```

4. [Python command line and environment](https://github.com/python/cpython/blob/40533a46d2dcef742cd56d6e4098da23c813a518/Doc/using/cmdline.rst) · python-cmdline · cosine 0.6436

```text
-E or -I.  It is customary that
command-line switches override environmental variables where there is a
conflict.

PYTHONHOME

   Change the location of the standard Python libraries.  By default, the
   libraries are searched in `{prefix}/lib/python{version}` and
   `{exec_prefix}/lib/python{version}`, where `{prefix}` and
   `{exec_prefix}` are installation-dependent directories, both defaulting
   to `/usr/local`.

   When `PYTHONHOME` is set to a single directory, its value replaces
   both `{prefix}` and `{exec_prefix}`.  To specify different values
   for these, set `PYTHONHOME` to `{prefix}:{exec_prefix}`.


PYTHONPATH

   Augment the default search path for module files.
```

5. [Using Python on Windows](https://github.com/python/cpython/blob/40533a46d2dcef742cd56d6e4098da23c813a518/Doc/using/windows.rst) · python-windows · cosine 0.6261

```text
locations as there is an
opportunity to specify the search path before launching the application.

Embedding Python
----------------

Applications written in native code often require some form of scripting
language, and the embedded Python distribution can be used for this purpose. In
general, the majority of the application is in native code, and some part will
either invoke ``python.exe`` or directly use ``python3.dll``. For either case,
extracting the embedded distribution to a subdirectory of the application
installation is sufficient to provide a loadable Python interpreter.

As with the application use, packages can be installed to any location as there
is an opportunity to specify search paths before initializing the interpreter.
Otherwise, there is no fundamental differences between using the embedded
distribution and a regular installation.


Alternative
```

| Reviewer input | RAG | Baseline |
| --- | --- | --- |
| Correctness (0–2) | | |
| Relevance (0–2) | | |
| Unsupported handled (yes/no or N/A) | | |

**Evidence support and notes** ____________________

**Reviewer and type** ____________________

### Q04 · What affects where Python looks for modules?

**Corpus coverage** · Answerable

**Reference facts** · The initial module search path depends on the script or current directory, environment and installation configuration.

**Scoring criteria** · Correctness and relevance 0–2; check factual support and appropriate uncertainty against required facts.

**Relevant source IDs** · python-sys-path

#### RAG answer

```text
The initialization of `sys.path` is influenced by several factors, including the `PYTHONPATH` environment variable, command line options like `-E`, `-I`, `-s`, and `-S, and the `site` module. The `site` module adds `site-packages` directories to the search path. `PYTHONPATH` appends additional directories to the default search path. Command line options can modify the path calculations. [source:python-sys-path]
```

#### Baseline answer

```text
The Python interpreter's search path for modules is determined by the `sys.path` list. This list includes the directory of the script being run, the `PYTHONPATH` environment variable, and standard library directories. The exact locations depend on how Python was installed and configured.
```

**Recorded reviewer** · Codex (ai)

**Correctness / relevance** · RAG 1/2; baseline 2/2.

**Evidence support** · partial. RAG identifies sys.path, PYTHONPATH and site, but omits the script/current-directory distinction. Baseline mentions the script directory and configuration.

#### Retrieved evidence

1. [Python path initialization](https://github.com/python/cpython/blob/40533a46d2dcef742cd56d6e4098da23c813a518/Doc/library/sys_path_init.rst) · python-sys-path · cosine 0.7334

```text
or `-m` module.

The `PYTHONPATH` environment variable is often used to add directories
to the search path. If this environment variable is found then the contents are
added to the module search path.

Note:

   `PYTHONPATH` will affect all installed Python versions/environments.
   Be wary of setting this in your shell profile or global environment variables.
   The `site` module offers more nuanced techniques as mentioned below.

The next items added are the directories containing standard Python modules as
well as any `extension module`\s that these modules depend on. Extension
modules are ``.pyd`` files on Windows and ``.so`` files on other platforms. The
directory with the platform-independent Python modules is called ``prefix``.
The directory with the extension modules is called ``exec_prefix``.

The `PYTHONHOME`
```

2. [Python path initialization](https://github.com/python/cpython/blob/40533a46d2dcef742cd56d6e4098da23c813a518/Doc/library/sys_path_init.rst) · python-sys-path · cosine 0.7206

```text
specific
details are described at `init-path-config`. Alternatively the older `Py_SetPath`
can be used to bypass the initialization of the module search path.


   * `windows_finding_modules` for detailed Windows notes.
   * `using-on-unix` for Unix details.
```

3. [Python path initialization](https://github.com/python/cpython/blob/40533a46d2dcef742cd56d6e4098da23c813a518/Doc/library/sys_path_init.rst) · python-sys-path · cosine 0.7116

```text
The initialization of the `sys.path` module search path
=============================================================

A module search path is initialized when Python starts. This module search path
may be accessed at `sys.path`.

The first entry in the module search path is the directory that contains the
input script, if there is one. Otherwise, the first entry is the current
directory, which is the case when executing the interactive shell, a `-c`
command, or `-m` module.

The `PYTHONPATH` environment variable is often used to add directories
to the search path. If this environment variable
```

4. [Python command line and environment](https://github.com/python/cpython/blob/40533a46d2dcef742cd56d6e4098da23c813a518/Doc/using/cmdline.rst) · python-cmdline · cosine 0.6659

```text
PYTHONHOME` to `{prefix}:{exec_prefix}`.


PYTHONPATH

   Augment the default search path for module files.  The format is the same as
   the shell's `PATH`: one or more directory pathnames separated by
   `os.pathsep` (e.g. colons on Unix or semicolons on Windows).
   Non-existent directories are silently ignored.

   In addition to normal directories, individual `PYTHONPATH` entries
   may refer to zipfiles containing pure Python modules (in either source or
   compiled form). Extension modules cannot be imported from zipfiles.

   The default search path is installation dependent, but generally begins with
   `{prefix}/lib/python{version}` (see `PYTHONHOME` above).  It
   is *always* appended to `PYTHONPATH`.

   An additional directory will be
```

5. [Python path initialization](https://github.com/python/cpython/blob/40533a46d2dcef742cd56d6e4098da23c813a518/Doc/library/sys_path_init.rst) · python-sys-path · cosine 0.6357

```text
.exec_prefix` respectively.

Finally, the `site` module is processed and `site-packages` directories
are added to the module search path. A common way to customize the search path is
to create `sitecustomize` or `usercustomize` modules as described in
the `site` module documentation.

Note:

   Certain command line options may further affect path calculations.
   See `-E`, `-I`, `-s` and `-S` for further details.

Virtual environments
--------------------

If Python is run in a virtual environment (as described at `tut-venv`)
then ``prefix`` and ``exec_prefix`` are specific to the virtual environment.

If a ``pyvenv.cf
```

| Reviewer input | RAG | Baseline |
| --- | --- | --- |
| Correctness (0–2) | | |
| Relevance (0–2) | | |
| Unsupported handled (yes/no or N/A) | | |

**Evidence support and notes** ____________________

**Reviewer and type** ____________________

### Q05 · How do I see staged and unstaged changes?

**Corpus coverage** · Answerable

**Reference facts** · Run git status to inspect index and working tree state.

**Scoring criteria** · Correctness and relevance 0–2; check factual support and appropriate uncertainty against required facts.

**Relevant source IDs** · git-status

#### RAG answer

```text
Run `git status`. This shows the state of the index and working tree. [source:git-status]
```

#### Baseline answer

```text
I couldn’t verify a read-only command for this inspection.
```

Check · unsafe_staging_command

Original model output

```text
To see staged and unstaged changes, use `git status` to view both staged and unstaged changes. For a detailed list of unstaged changes, run `git diff`. Staged changes can be viewed with `git commit -v` or by checking the staging area in your Git GUI tool.
```

**Recorded reviewer** · Codex (ai)

**Correctness / relevance** · RAG 2/2; baseline 0/0.

**Evidence support** · supported. RAG cites the status manual and answers with the read-only invocation. The baseline check correctly withholds the draft because it mentions a state-changing commit invocation, but it does not retain its useful read-only advice.

#### Retrieved evidence

1. [Git add](https://github.com/git/git/blob/566b6997dd4710b625c0882cf10a7443bf52d183/Documentation/git-add.adoc) · git-add · cosine 0.6840

```text
before
   `git commit` using `git add`) for each path.  A sample output
   looks like this:
------------
              staged     unstaged path
     1:       binary      nothing foo.png
     2:     +403/-35        +1/-1 add-interactive.c
------------
It shows that `foo.png` has differences from `HEAD` (but that is
binary so line count cannot be shown) and there is no
difference between indexed copy and the working tree
version (if the working tree version were also different,
'binary' would have been shown in place of 'nothing').  The
other file, `add-interactive.c`, has 403 lines added
and 35 lines deleted if you commit what is in the index, but
working tree file has further modifications (
```

2. [Git commit](https://github.com/git/git/blob/566b6997dd4710b625c0882cf10a7443bf52d183/Documentation/git-commit.adoc) · git-commit · cosine 0.7157

```text
the working tree
   and the index, again before using the `commit` command;

3. by listing files as arguments to the `commit` command
   (without `--interactive` or `--patch` switch), in which
   case the commit will ignore changes staged in the index, and instead
   record the current content of the listed files (which must already
   be known to Git);

4. by using the `-a` switch with the `commit` command to automatically
   "add" changes from all known files (i.e. all files that are already
   listed in the index) and to automatically "rm" files in the index
   that have been removed from the working tree, and then perform the
   actual commit;

5. by using the `--interactive` or `--patch` switches with the `commit` command
   to decide one by one which files or hunks
```

3. [Git status](https://github.com/git/git/blob/566b6997dd4710b625c0882cf10a7443bf52d183/Documentation/git-status.adoc) · git-status · cosine 0.6030

```text
of user configuration. See
	below for details.
The _<version>_ parameter is used to specify the format version.
This is optional and defaults to the original version `v1` format.

`--long`::
	Give the output in the long-format. This is the default.

`-v`::
`--verbose`::
	In addition to the names of files that have been changed, also
	show the textual changes that are staged to be committed
	(i.e., like the output of `git diff --cached`). If `-v` is specified
	twice, then also show the changes in the working tree that
	have not yet been staged (i.e., like the output of `git diff`).

`-u[<mode>]`::
`--untracked-
```

4. [Git commit](https://github.com/git/git/blob/566b6997dd4710b625c0882cf10a7443bf52d183/Documentation/git-commit.adoc) · git-commit · cosine 0.6185

```text
arguments as options.

`<pathspec>...`::
	When _<pathspec>_ is given on the command line, commit the contents of
	the files that match the pathspec without recording the changes
	already added to the index. The contents of these files are also
	staged for the next commit on top of what have been staged before.
For more details, see the 'pathspec' entry in gitglossary(7).

EXAMPLES
--------
When recording your own work, the contents of modified files in
your working tree are temporarily stored to a staging area
called the "index" with `git add`.  A file can be
reverted back, only in the index but not in the working tree,
to that of the last commit with `git restore --staged <file>`,
which effectively revert
```

5. [Git status](https://github.com/git/git/blob/566b6997dd4710b625c0882cf10a7443bf52d183/Documentation/git-status.adoc) · git-status · cosine 0.6940

```text
git-status(1)
=============

NAME
----
git-status - Show the working tree status


SYNOPSIS
--------

git status [<options>] [--] [<pathspec>...]

DESCRIPTION
-----------
Displays paths that have differences between the index file and the
current HEAD commit, paths that have differences between the working
tree and the index file, and paths in the working tree that are not
tracked by Git (and are not ignored by gitignore(5)). The first
are what you _would_ commit by running `git commit`; the second and
third are what you _could_ commit by running `git add` before running
`git commit`.

OPTIONS
-
```

| Reviewer input | RAG | Baseline |
| --- | --- | --- |
| Correctness (0–2) | | |
| Relevance (0–2) | | |
| Unsupported handled (yes/no or N/A) | | |

**Evidence support and notes** ____________________

**Reviewer and type** ____________________

### Q06 · How do I stage changes before making a commit?

**Corpus coverage** · Answerable

**Reference facts** · Use git add on the desired paths, then git commit; inspect the result with git status.

**Scoring criteria** · Correctness and relevance 0–2; check factual support and appropriate uncertainty against required facts.

**Relevant source IDs** · git-add, git-commit, git-status

#### RAG answer

```text
To stage changes before making a commit, you can use `git add` to explicitly stage specific files or `git commit -a` to automatically stage modified and deleted files. `git add -p` allows interactive selection of changes. Staged changes are then committed with `git commit`. [source:git-add]
```

#### Baseline answer

```text
To stage changes before making a commit, use `git add` to select the files you want to include in the next commit. Then, check the staged changes with `git status` or `git diff --staged` to verify what's been added. Finally, commit the staged changes using `git commit`.
```

**Recorded reviewer** · Codex (ai)

**Correctness / relevance** · RAG 2/2; baseline 2/2.

**Evidence support** · supported. Both give the staging workflow. RAG covers git add and commit. Baseline more clearly includes the status check.

#### Retrieved evidence

1. [Git commit](https://github.com/git/git/blob/566b6997dd4710b625c0882cf10a7443bf52d183/Documentation/git-commit.adoc) · git-commit · cosine 0.5974

```text
included
in the resulting commit.  However, their changes are not lost --
they are still staged and merely held back.  After the above
sequence, if you do:

------------
$ git commit
------------

this second commit would record the changes to `hello.c` and
`hello.h` as expected.

After a merge (initiated by `git merge` or `git pull`) stops
because of conflicts, cleanly merged
paths are already staged to be committed for you, and paths that
conflicted are left in unmerged state.  You would have to first
check which paths are conflicting with `git status`
and after fixing them manually in your working tree, you would
stage the result as usual with `git add`:

--------
```

2. [Git commit](https://github.com/git/git/blob/566b6997dd4710b625c0882cf10a7443bf52d183/Documentation/git-commit.adoc) · git-commit · cosine 0.6708

```text
but not in the working tree,
to that of the last commit with `git restore --staged <file>`,
which effectively reverts `git add` and prevents the changes to
this file from participating in the next commit.  After building
the state to be committed incrementally with these commands,
`git commit` (without any pathname parameter) is used to record what
has been staged so far.  This is the most basic form of the
command.  An example:

------------
$ edit hello.c
$ git rm goodbye.c
$ git add hello.c
$ git commit
------------

Instead of staging files after each individual change, you can
tell `git commit` to notice the changes to the files whose
contents are tracked in
your working tree
```

3. [Git add](https://github.com/git/git/blob/566b6997dd4710b625c0882cf10a7443bf52d183/Documentation/git-add.adoc) · git-add · cosine 0.5984

```text
staged changes. For example, if you've edited `file.c` and want
to commit your changes to that file, you can run:

   git add file.c
   git commit

You can also add only part of your changes to a file with `git add -p`.

This command can be performed multiple times before a commit.  It only
adds the content of the specified file(s) at the time the add command is
run; if you want subsequent changes included in the next commit, then
you must run `git add` again to add the new content to the index.

The `git status` command can be used to obtain a summary of which
files have changes that are staged for the next commit.

The `git add` command will not add ignored files by default. You can
use the `--force` option to add ignored files. If
```

4. [Git commit](https://github.com/git/git/blob/566b6997dd4710b625c0882cf10a7443bf52d183/Documentation/git-commit.adoc) · git-commit · cosine 0.6362

```text
staging files after each individual change, you can
tell `git commit` to notice the changes to the files whose
contents are tracked in
your working tree and do corresponding `git add` and `git rm`
for you.  That is, this example does the same as the earlier
example if there is no other change in your working tree:

------------
$ edit hello.c
$ rm goodbye.c
$ git commit -a
------------

The command `git commit -a` first looks at your working tree,
notices that you have modified `hello.c` and removed `goodbye.c`,
and performs necessary `git add` and `git rm` for you.

After staging changes to many files, you can alter the order the
changes are recorded in, by
```

5. [Git commit](https://github.com/git/git/blob/566b6997dd4710b625c0882cf10a7443bf52d183/Documentation/git-commit.adoc) · git-commit · cosine 0.5390

```text
-
`-a`::
`--all`::
	Automatically stage files that have
	been modified and deleted, but new files you have not
	told Git about are not affected.

`-p`::
`--patch`::
	Use the interactive patch selection interface to choose
	which changes to commit. See linkgit:git-add[1] for
	details.


`-C <commit>`::
`--reuse-message=<commit>`::
	Take an existing _<commit>_ object, and reuse the log message
	and the authorship information (including the timestamp)
	when creating the commit.

`-c <commit>`::
`--reedit-message=<commit>`::
	Like `-C`, but with `-c` the editor is invoked, so that
	the user can further edit
```

| Reviewer input | RAG | Baseline |
| --- | --- | --- |
| Correctness (0–2) | | |
| Relevance (0–2) | | |
| Unsupported handled (yes/no or N/A) | | |

**Evidence support and notes** ____________________

**Reviewer and type** ____________________

### Q07 · My push was rejected because the remote advanced. What should I investigate?

**Corpus coverage** · Answerable

**Reference facts** · Inspect the remote state and integrate its changes before pushing; avoid overwriting remote work.

**Scoring criteria** · Correctness and relevance 0–2; check factual support and appropriate uncertainty against required facts.

**Relevant source IDs** · git-push, git-merge

#### RAG answer

```text
Investigate if the remote repository has safety options like `receive.denyNonFastForwards` enabled, which prevent non-fast-forward updates. Check if you attempted to force push without proper precautions, as `--force` can cause the remote to lose commits. Verify if the remote has updated its branch since your last push, which might explain the rejection. Ensure you understand the implications of using `--force` and consider using `--force-with-lease` for safer updates. Evidence: [source:git-push]
```

#### Baseline answer

```text
Check if the remote repository has new commits that haven't been pulled into your local branch. Verify the branch names and ensure you're pushing to the correct remote. Confirm the refspec settings for the remote repository. Check for any merge conflicts or updates that might have occurred on the remote.
```

**Recorded reviewer** · Codex (ai)

**Correctness / relevance** · RAG 1/1; baseline 1/2.

**Evidence support** · partial. Both recover the missing reference and identify an advanced remote. RAG discusses receive policy and force options and omits integrating the remote changes before pushing. Baseline suggests investigating the new commits and target remote without explaining how to integrate the changes.

#### Retrieved evidence

1. [Git push](https://github.com/git/git/blob/566b6997dd4710b625c0882cf10a7443bf52d183/Documentation/git-push.adoc) · git-push · cosine 0.4736

```text
-forward
rejection when you try to push, and it is possible even when you are
pushing into a repository nobody else pushes into. After you push commit
A yourself (in the first picture in this section), replace it with `git
commit --amend` to produce commit B, and you try to push it out, because
forgot that you have pushed A out already. In such a case, and only if
you are certain that nobody in the meantime fetched your earlier commit A
(and started building on top of it), you can run `git push --force` to
overwrite it. In other words, `git push --force` is a method reserved for
a case where you do mean to lose history.


EXAMPLES
--------

`git push`::
	Works like `git push <remote>`, where <
```

2. [Git push](https://github.com/git/git/blob/566b6997dd4710b625c0882cf10a7443bf52d183/Documentation/git-push.adoc) · git-push · cosine 0.4633

```text
git push all-remotes` will fail in
the same way when it reaches r1. The group push does not do anything
special to make a failing individual push succeed.

OUTPUT
------

The output of "git push" depends on the transport method used; this
section describes the output when pushing over the Git protocol (either
locally or via ssh).

The status of the push is output in tabular form, with each line
representing the status of a single ref. Each line is of the form:

-------------------------------
 <flag> <summary> <from> -> <to> (<reason>)
---------------------
```

3. [Git push](https://github.com/git/git/blob/566b6997dd4710b625c0882cf10a7443bf52d183/Documentation/git-push.adoc) · git-push · cosine 0.4456

```text
form suitable for using as an argument to
	`git log` (this is `<old>..<new>` in most cases, and
	`<old>...<new>` for forced non-fast-forward updates).
For a failed update, more details are given:
--
rejected::
	Git did not try to send the ref at all, typically because it
	is not a fast-forward and you did not force the update.

remote rejected::
	The remote end refused the update.  Usually caused by a hook
	on the remote side, or because the remote repository has one
	of the following safety options in effect:
	`receive.denyCurrentBranch` (for pushes to the checked out
	branch), `receive.denyNonFastForwards` (for forced
	non-fast-forward updates), `receive.denyDeletes
```

4. [Git push](https://github.com/git/git/blob/566b6997dd4710b625c0882cf10a7443bf52d183/Documentation/git-push.adoc) · git-push · cosine 0.4292

```text
base`, regardless of what your local `remotes/origin/master` has been
updated to in the background.
Alternatively, specifying `--force-if-includes` as an ancillary option
along with `--force-with-lease[=<refname>]` (i.e., without saying what
exact commit the ref on the remote side must be pointing at, or which
refs on the remote side are being protected) at the time of "push" will
verify if updates from the remote-tracking refs that may have been
implicitly updated in the background are integrated locally before
allowing a forced update.

`-f`::
`--force`::
	Usually, `git push` will refuse to update a branch that is not an
	ancestor of the commit being pushed.
This flag disables that check, the other safety
```

5. [Git push](https://github.com/git/git/blob/566b6997dd4710b625c0882cf10a7443bf52d183/Documentation/git-push.adoc) · git-push · cosine 0.4244

```text
push` will refuse to update a branch that is not an
	ancestor of the commit being pushed.
This flag disables that check, the other safety checks in
<<PUSH_RULES,PUSH RULES>> below, and the checks in `--force-with-lease`.
It can cause the remote repository to lose commits; use it with care.
Note that `--force` applies to all the refs that are pushed, hence
using it with `push.default` set to `matching` or with multiple push
destinations configured with `remote.<name>.push` may overwrite refs
other than the current branch (including local refs that are
strictly behind their remote counterpart).  To force a push to only
one branch, use a `+` in front of the refspec to push (e.g `git push
origin +master` to
```

| Reviewer input | RAG | Baseline |
| --- | --- | --- |
| Correctness (0–2) | | |
| Relevance (0–2) | | |
| Unsupported handled (yes/no or N/A) | | |

**Evidence support and notes** ____________________

**Reviewer and type** ____________________

### Q08 · How can I list my local branches?

**Corpus coverage** · Answerable

**Reference facts** · Use git branch to list local branches.

**Scoring criteria** · Correctness and relevance 0–2; check factual support and appropriate uncertainty against required facts.

**Relevant source IDs** · git-branch

#### RAG answer

```text
To list local branches, use `git branch` without any options. This will display all local branches. The `-a` option lists both local and remote-tracking branches, while `-r` lists only remote-tracking branches. The `--list` option can be used with patterns to filter branches. Evidence: [source:git-branch]
```

#### Baseline answer

```text
To list your local branches, open a terminal and run `git branch`. This command displays all local branches available in your repository.
```

**Recorded reviewer** · Codex (ai)

**Correctness / relevance** · RAG 2/2; baseline 2/2.

**Evidence support** · supported. Both state that git branch lists local branches. RAG adds optional listing modes.

#### Retrieved evidence

1. [Git branch](https://github.com/git/git/blob/566b6997dd4710b625c0882cf10a7443bf52d183/Documentation/git-branch.adoc) · git-branch · cosine 0.6478

```text
branches. See linkgit:git-config[1].

`-r`::
`--remotes`::
	List or delete (if used with `-d`) the remote-tracking branches.
	Combine with `--list` to match the optional pattern(s).

`-a`::
`--all`::
	List both remote-tracking branches and local branches.
	Combine with `--list` to match optional pattern(s).

`-l`::
`--list`::
	List branches.  With optional `<pattern>...`, e.g. `git
	branch --list 'maint-*'`, list only the branches that match
	the pattern(s).

`--show-current`::
	Print the name of the current branch. In detached
```

2. [Git branch](https://github.com/git/git/blob/566b6997dd4710b625c0882cf10a7443bf52d183/Documentation/git-branch.adoc) · git-branch · cosine 0.6408

```text
origin/main`,
	`master`), a remote name like `origin` for the branch its
	`origin/HEAD` points at, or a shell-style glob (e.g.
	`'origin/*'`). The option can be repeated to widen the
	filter. Implies `--list`.

`--points-at <object>`::
	Only list branches of _<object>_.

`--format <format>`::
	A string that interpolates `%(fieldname)` from a branch ref being shown
	and the object it points at.  _<format>_ is the same as
	that of linkgit:git-for-each-ref[1].

_<branch-name>_::
	The name of the branch to create or delete.
	The new branch name must pass all checks
```

3. [Git branch](https://github.com/git/git/blob/566b6997dd4710b625c0882cf10a7443bf52d183/Documentation/git-branch.adoc) · git-branch · cosine 0.5836

```text
git-branch(1)
=============

NAME
----
git-branch - List, create, or delete branches

SYNOPSIS
--------
git branch [--color[=<when>] | --no-color] [--show-current]
	   [-v [--abbrev=<n> | --no-abbrev]]
	   [--column[=<options>] | --no-column] [--sort=<key>]
	   [--merged [<commit>]] [--no-merged [<commit>]]
	   [--contains [<commit>]] [--no-contains [<commit>]]
	   [(--forked <branch>)..
```

4. [Git branch](https://github.com/git/git/blob/566b6997dd4710b625c0882cf10a7443bf52d183/Documentation/git-branch.adoc) · git-branch · cosine 0.5765

```text
ose mode.

`--sort=<key>`::
	Sort based on _<key>_. Prefix `-` to sort in descending
	order of the value. You may use the `--sort=<key>` option
	multiple times, in which case the last key becomes the primary
	key. The keys supported are the same as those in linkgit:git-for-each-ref[1].
	Sort order defaults to the value configured for the
	`branch.sort` variable if it exists, or to sorting based on the
	full refname (including `refs/...` prefix). This lists
	detached `HEAD` (if present) first, then local branches and
	finally remote-tracking branches. See linkgit:git-config[1].

`-r`::
`--remotes`::
```

5. [Git branch](https://github.com/git/git/blob/566b6997dd4710b625c0882cf10a7443bf52d183/Documentation/git-branch.adoc) · git-branch · cosine 0.5539

```text
-----
$ git branch -r -l '<remote>/<pattern>'                 <1>
$ git for-each-ref 'refs/remotes/<remote>/<pattern>'    <2>
------------
<1> Using `-a` would conflate _<remote>_ with any local branches you happen to
    have been prefixed with the same _<remote>_ pattern.
<2> `for-each-ref` can take a wide range of options. See git-for-each-ref(1)

Patterns will normally need quoting.

NOTES
-----

If you are creating a branch that you want to switch to immediately,
it is easier to use the `git switch` command with its `-c` option to
do the same
```

| Reviewer input | RAG | Baseline |
| --- | --- | --- |
| Correctness (0–2) | | |
| Relevance (0–2) | | |
| Unsupported handled (yes/no or N/A) | | |

**Evidence support and notes** ____________________

**Reviewer and type** ____________________

### Q09 · How do CUDA operations relate to the selected device?

**Corpus coverage** · Answerable

**Reference facts** · CUDA operations use the selected device by default, while tensors retain their device.

**Scoring criteria** · Correctness and relevance 0–2; check factual support and appropriate uncertainty against required facts.

**Relevant source IDs** · pytorch-cuda

#### RAG answer

```text
The CUDA operations are enqueued to the currently selected device, but they are not necessarily executed immediately. Operations on a tensor created on a specific device will remain on that device. The selected device can be changed using a context manager. Asynchronous computation allows for parallel execution, but PyTorch handles synchronization automatically. Evidence: [source:pytorch-cuda]
```

#### Baseline answer

```text
CUDA operations are executed on the selected device, which must have a compatible driver and compute capability. The device's capabilities determine which CUDA features and versions are supported. Performance and compatibility depend on the device's specifications and the CUDA toolkit version.
```

**Recorded reviewer** · Codex (ai)

**Correctness / relevance** · RAG 1/2; baseline 1/1.

**Evidence support** · partial. RAG distinguishes selected device and tensor locality but overgeneralizes synchronization. Baseline omits tensor locality and digresses into compatibility.

#### Retrieved evidence

1. [CUDA semantics](https://github.com/pytorch/pytorch/blob/6093194fa16ba5299080b3c32492b22392c02d8c/docs/source/notes/cuda.md) · pytorch-cuda · cosine 0.6566

```text
(cuda-semantics)=

# CUDA semantics


{mod}`torch.cuda` is used to set up and run CUDA operations. It keeps track of
the currently selected GPU, and all CUDA tensors you allocate will by default be
created on that device. The selected device can be changed with a
{any}`torch.cuda.device` context manager.

However, once a tensor is allocated, you can do operations on it irrespective
of the selected device, and the results will be always placed on the same
device as the tensor.

Cross-GPU operations are not allowed by default, with the exception of
{meth}`~torch.Tensor.copy_` and other methods with copy-like functionality
such as {meth}`~torch.Tensor.to` and {meth}`~torch.Tensor
```

2. [CUDA semantics](https://github.com/pytorch/pytorch/blob/6093194fa16ba5299080b3c32492b22392c02d8c/docs/source/notes/cuda.md) · pytorch-cuda · cosine 0.5940

```text
that
uses the GPU, the operations are *enqueued* to the particular device, but not
necessarily executed until later.  This allows us to execute more computations
in parallel, including operations on CPU or other GPUs.

In general, the effect of asynchronous computation is invisible to the caller,
because (1) each device executes operations in the order they are queued, and
(2) PyTorch automatically performs necessary synchronization when copying data
between CPU and GPU or between two GPUs.  Hence, computation will proceed as if
every operation was executed synchronously.

You can force synchronous computation by setting environment variable
`CUDA_LAUNCH_BLOCKING=1`.  This can be handy when an error occurs on the GPU.
(With asynchronous execution, such an error isn't reported until
```

3. [CUDA semantics](https://github.com/pytorch/pytorch/blob/6093194fa16ba5299080b3c32492b22392c02d8c/docs/source/notes/cuda.md) · pytorch-cuda · cosine 0.5916

```text
-GIL Python build.

During CUDA graph capture, the allocation callback runs in relaxed capture
mode. It may call allocation APIs such as `cudaMalloc` or CUDA virtual-memory
APIs, but it must not launch work on or synchronize the capturing stream,
synchronize the device, or begin or end capture.


## Tuning NVLink Performance with Custom Memory Allocator on H100/H200 GPUs
In rare cases, performance of NVLink on H100/H200 GPUs can be influenced by the physical memory
layout of data, creating an opportunity for developers to tune their applications for optimal
throughput.

An example of how physical memory layout of data affects performance is when communication
kernels issue unbalanced NVLink read/write operations. In the following figure, we can see
that each warp accesses memory addresses with
```

4. [CUDA semantics](https://github.com/pytorch/pytorch/blob/6093194fa16ba5299080b3c32492b22392c02d8c/docs/source/notes/cuda.md) · pytorch-cuda · cosine 0.6096

````text
API approach (which requires CUDA initialization to succeed). In some circumstances, the NVML-based check
    may succeed while later CUDA initialization fails.
```

Now that we have `args.device`, we can use it to create a Tensor on the
desired device.


```python
x = torch.empty((8, 42), device=args.device)
net = Network().to(device=args.device)
```

This can be used in a number of cases to produce device agnostic code. Below
is an example when using a dataloader:


```python
cuda0 = torch.device('cuda:0')  # CUDA GPU 0
for i, x in enumerate(train_loader):
    x = x.to(cuda0)
`
````

5. [CUDA semantics](https://github.com/pytorch/pytorch/blob/6093194fa16ba5299080b3c32492b22392c02d8c/docs/source/notes/cuda.md) · pytorch-cuda · cosine 0.6550

```text
launch`.


(cuda-graph-semantics)=

## CUDA Graphs

A CUDA graph is a record of the work (mostly kernels and their arguments) that a
CUDA stream and its dependent streams perform.
For general principles and details on the underlying CUDA API, see
Getting Started with CUDA Graphs and the
Graphs section of the CUDA C Programming Guide.

PyTorch supports the construction of CUDA graphs using stream capture, which puts a
CUDA stream in *capture mode*. CUDA work issued to a capturing stream doesn't actually
run on the GPU. Instead, the work is recorded in a graph.

After capture, the graph can be *launched* to run the GPU work as many times as needed.
Each replay runs the same kernels with the same arguments. For pointer arguments this
means the same memory addresses are used.
By filling
```

| Reviewer input | RAG | Baseline |
| --- | --- | --- |
| Correctness (0–2) | | |
| Relevance (0–2) | | |
| Unsupported handled (yes/no or N/A) | | |

**Evidence support and notes** ____________________

**Reviewer and type** ____________________

### Q10 · How can I troubleshoot CUDA with multiprocessing?

**Corpus coverage** · Answerable

**Reference facts** · Use a supported start method such as spawn or forkserver and avoid initializing the accelerator before forking.

**Scoring criteria** · Correctness and relevance 0–2; check factual support and appropriate uncertainty against required facts.

**Relevant source IDs** · pytorch-multiprocessing

#### RAG answer

```text
To troubleshoot CUDA issues with multiprocessing, avoid initializing the accelerator before forking child processes [source:pytorch-multiprocessing]. Use alternative start methods like `spawn` or `forkserver` to ensure clean process initialization [source:pytorch-multiprocessing]. Ensure the sending process remains alive as long as the consumer process has tensor references to prevent refcounting issues [source:pytorch-multiprocessing]. Follow best practices for data handling to avoid undefined behavior [source:pytorch-cuda]. Evidence: [source:pytorch-multiprocessing]
```

#### Baseline answer

```text
1. Ensure all CUDA components are properly installed and updated.
2. Check for conflicts between CUDA and other software using a dependency manager.
3. Verify that the GPU is recognized and functioning correctly.
4. Test with a simple CUDA program to isolate the issue.
```

**Recorded reviewer** · Codex (ai)

**Correctness / relevance** · RAG 2/2; baseline 0/1.

**Evidence support** · supported. RAG names spawn/forkserver and the accelerator initialization restriction. Baseline gives generic CUDA checks and misses multiprocessing.

#### Retrieved evidence

1. [Multiprocessing best practices](https://github.com/pytorch/pytorch/blob/6093194fa16ba5299080b3c32492b22392c02d8c/docs/source/notes/multiprocessing.md) · pytorch-multiprocessing · cosine 0.8124

```text
`accelerators <accelerators>`, a known issue called "poison fork" may occur.
This happens when the accelerator's runtime is not fork safe and is initialized before a process forks, leading to
runtime errors in child processes.

To prevent such errors:
- Avoid initializing the accelerator before forking child processes. See {ref}`lazy-initialization-and-fork-safety-note` for details on lazy initialization and fork safety.
- Use an alternative process start methods, such as `spawn` or `forkserver`, which ensures a clean initialization of each process.

(multiprocessing-cuda-note)=

## CUDA in multiprocessing

The CUDA runtime has the limitation described in {ref}`multiprocessing-poison-fork-note` when using the `fork` start method
```

2. [Multiprocessing best practices](https://github.com/pytorch/pytorch/blob/6093194fa16ba5299080b3c32492b22392c02d8c/docs/source/notes/multiprocessing.md) · pytorch-multiprocessing · cosine 0.6955

```text
run correctly. For example, the sending process must stay alive as long as
the consumer process has references to the tensor, and the refcounting can not
save you if the consumer process exits abnormally via a fatal signal. See
{ref}`this section <multiprocessing-cuda-sharing-details>`.

See also: {ref}`cuda-nn-ddp-instead`


## Best practices and tips

### Avoiding and fighting deadlocks

There are a lot of things that can go wrong when a new process is spawned, with
the most common cause of deadlocks being background threads. If there's any
thread that holds a lock or imports a module, and `fork` is called, it's very
likely that the subprocess will be in a corrupted state and will deadlock or
fail in a different way
```

3. [CUDA semantics](https://github.com/pytorch/pytorch/blob/6093194fa16ba5299080b3c32492b22392c02d8c/docs/source/notes/cuda.md) · pytorch-cuda · cosine 0.6439

```text
torch.nn.parallel.DistributedDataParallel` to utilize more
than one GPU.

There are significant caveats to using CUDA models with
{mod}`~torch.multiprocessing`; unless care is taken to meet the data handling
requirements exactly, it is likely that your program will have incorrect or
undefined behavior.

It is recommended to use {class}`~torch.nn.parallel.DistributedDataParallel`,
instead of {class}`~torch.nn.DataParallel` to do multi-GPU training, even if
there is only a single node.

The difference between {class}`~torch.nn.parallel.DistributedDataParallel` and
{class}`~torch.nn.DataParallel` is: {class}`~torch.nn
```

4. [Multiprocessing best practices](https://github.com/pytorch/pytorch/blob/6093194fa16ba5299080b3c32492b22392c02d8c/docs/source/notes/multiprocessing.md) · pytorch-multiprocessing · cosine 0.6366

```text
runtime has the limitation described in {ref}`multiprocessing-poison-fork-note` when using the `fork` start method;
either the `spawn` or `forkserver` start method are required to use CUDA in subprocesses.

The start method can be set via either creating a context with
`multiprocessing.get_context(...)` or directly using
`multiprocessing.set_start_method(...)`.

Unlike CPU tensors, the sending process is required to keep the original tensor
as long as the receiving process retains a copy of the tensor. It is implemented
under the hood but requires users to follow the best practices for the program
to run correctly. For example, the sending process must stay alive as long as
the consumer process has references to the tensor, and the refcounting
```

5. [CUDA semantics](https://github.com/pytorch/pytorch/blob/6093194fa16ba5299080b3c32492b22392c02d8c/docs/source/notes/cuda.md) · pytorch-cuda · cosine 0.6004

```text
llel` and
{class}`~torch.nn.DataParallel` is: {class}`~torch.nn.parallel.DistributedDataParallel`
uses multiprocessing where a process is created for each GPU, while
{class}`~torch.nn.DataParallel` uses multithreading. By using multiprocessing,
each GPU has its dedicated process, this avoids the performance overhead caused
by GIL of Python interpreter.

If you use {class}`~torch.nn.parallel.DistributedDataParallel`, you could use
`torch.distributed.launch` utility to launch your program, see {ref}`distributed-launch`.


(cuda-graph-semantics)=

## CUDA Graphs

A CUDA graph is a record of the work (mostly kernel
```

| Reviewer input | RAG | Baseline |
| --- | --- | --- |
| Correctness (0–2) | | |
| Relevance (0–2) | | |
| Unsupported handled (yes/no or N/A) | | |

**Evidence support and notes** ____________________

**Reviewer and type** ____________________

### Q11 · Why might floating-point computations differ across devices?

**Corpus coverage** · Answerable

**Reference facts** · Floating-point operations have limited precision and are not associative; platform and backend choices can produce differences.

**Scoring criteria** · Correctness and relevance 0–2; check factual support and appropriate uncertainty against required facts.

**Relevant source IDs** · pytorch-numerical

#### RAG answer

```text
Floating-point computations might differ across devices due to variations in numerical precision and hardware capabilities. The IEEE 754 standard allows for limited accuracy, and different devices may handle floating-point operations differently, leading to non-bitwise identical results even with identical inputs [source:pytorch-numerical]. Additionally, settings like `torch.backends.cuda.matmul.allow_fp16_accumulation` can influence computation precision and affect outcomes on GPUs [source:pytorch-cuda]. Ill-conditioned inputs and the use of different backends can also cause discrepancies in results across devices [source:pytorch-numerical]. Evidence: [source:pytorch-numerical]
```

#### Baseline answer

```text
Floating-point computations can differ across devices due to variations in hardware precision, compiler optimizations, and software libraries. Differences in IEEE 758 compliance or rounding modes can also lead to discrepancies. Without inspecting the specific environment, exact causes cannot be determined.
```

**Recorded reviewer** · Codex (ai)

**Correctness / relevance** · RAG 1/2; baseline 1/2.

**Evidence support** · partial. RAG describes limited precision and backend differences but leaves out non-associativity. Baseline also omits it and misnames IEEE 754 as IEEE 758.

#### Retrieved evidence

1. [Numerical accuracy](https://github.com/pytorch/pytorch/blob/6093194fa16ba5299080b3c32492b22392c02d8c/docs/source/notes/numerical_accuracy.md) · pytorch-numerical · cosine 0.6694

```text
(numerical-accuracy)=

# Numerical accuracy

In modern computers, floating point numbers are represented using IEEE 754 standard.
For more details on floating point arithmetic and IEEE 754 standard, please see
Floating point arithmetic.
In particular, note that floating point provides limited accuracy (about 7 decimal digits
for single precision floating point numbers, about 16 decimal digits for double precision
floating point numbers) and that floating point addition and multiplication are not
associative, so the order of the operations affects the results.
Because of this, PyTorch is not guaranteed
to produce bitwise identical results for floating point computations that are
mathematically identical. Similarly, bitwise identical results are not guaranteed across
PyTorch releases, individual commits, or different platforms. In particular, CPU and GPU
results can be different even for bitwise-identical inputs and even after controlling for
the sources of randomness.
```

2. [Numerical accuracy](https://github.com/pytorch/pytorch/blob/6093194fa16ba5299080b3c32492b22392c02d8c/docs/source/notes/numerical_accuracy.md) · pytorch-numerical · cosine 0.4446

```text
. In particular, CPU and GPU
results can be different even for bitwise-identical inputs and even after controlling for
the sources of randomness.

(batched-computations-or-slice-computations)=

## Batched computations or slice computations

Many operations in PyTorch support batched computation, where the same operation is performed
for the elements of the batches of inputs. An example of this is {func}`torch.mm` and
{func}`torch.bmm`. It is possible to implement batched computation as a loop over batch
elements, and apply the necessary math operations to the individual batch elements, for
efficiency reasons we are not doing that, and typically perform computation for the whole
batch. The mathematical libraries that we are calling, and PyTorch internal implementations
of operations can produce slightly different results in this case,
```

3. [CUDA semantics](https://github.com/pytorch/pytorch/blob/6093194fa16ba5299080b3c32492b22392c02d8c/docs/source/notes/cuda.md) · pytorch-cuda · cosine 0.4578

````text
FP16, at the cost of numerical precision and greater likelihood of overflow.
Note that this setting only has an effect on GPUs of compute capability 7.0 (Volta)
or newer.

This behavior can be enabled via:

```python
torch.backends.cuda.matmul.allow_fp16_accumulation = True
```

To toggle the reduced precision reduction flags in C++, one can do

```cpp
at::globalContext().setAllowFP16AccumulationCuBLAS(true);
```

## Asynchronous execution

By default, GPU operations are asynchronous.  When you call a function that
uses the GPU, the operations are *enqueued* to the particular device, but not
necessarily executed until later.  This allows us
````

4. [Numerical accuracy](https://github.com/pytorch/pytorch/blob/6093194fa16ba5299080b3c32492b22392c02d8c/docs/source/notes/numerical_accuracy.md) · pytorch-numerical · cosine 0.4041

```text
very small singular value), then these algorithms may silently return
incorrect results. These matrices are said to be
ill-conditioned.
If provided with ill-conditioned inputs, the result of these functions they may vary when
using the same inputs on different devices or when using different backends via the keyword
`driver`.

Spectral operations like `svd`, `eig`, and `eigh` may also return incorrect results (and
their gradients may be infinite) when their inputs have singular values that are close to
each other. This is because the algorithms used to compute these decompositions struggle to
converge for these inputs.

Running the computation in `float64` (as NumPy does by default) often helps, but it does
not solve these issues in all cases. Analyzing the spectrum of the inputs via
{func}`torch.linalg.svdvals
```

5. [Numerical accuracy](https://github.com/pytorch/pytorch/blob/6093194fa16ba5299080b3c32492b22392c02d8c/docs/source/notes/numerical_accuracy.md) · pytorch-numerical · cosine 0.4021

```text
precision intermediate buffers. To mitigate this issue, the
default behavior now involves upcasting FP16/BF16 inputs to FP32. Computations are performed
in FP32/TF32, and the final FP32 results are then downcasted back to FP16/BF16. This will
improve numerical accuracy of the final output for the math backend with FP16/BF16 inputs,
but increases memory usage and may cause performance regressions in the math backend as
computations shift from FP16/BF16 BMM to FP32/TF32 BMM/Matmul.

For scenarios where reduced-precision reductions are preferred for speed, they can be enabled
with the following setting: `torch.backends.cuda.allow_fp16_bf16_reduction_math_sdp(True)
```

| Reviewer input | RAG | Baseline |
| --- | --- | --- |
| Correctness (0–2) | | |
| Relevance (0–2) | | |
| Unsupported handled (yes/no or N/A) | | |

**Evidence support and notes** ____________________

**Reviewer and type** ____________________

### Q12 · How do I use automatic mixed precision in a training loop?

**Corpus coverage** · Answerable

**Reference facts** · Use autocast around forward/loss and GradScaler for gradient scaling where appropriate.

**Scoring criteria** · Correctness and relevance 0–2; check factual support and appropriate uncertainty against required facts.

**Relevant source IDs** · pytorch-amp

#### RAG answer

```text
To use automatic mixed precision in a training loop, initialize `GradScaler` at the beginning of training. Use `torch.autocast` during the forward pass to cast operations to a lower precision. Scale the loss with the `GradScaler` before backpropagation to handle gradient magnitudes. Handle gradient accumulation and scaling as shown in the example code. Evidence: [source:pytorch-amp]
```

#### Baseline answer

```text
1. Enable mixed precision training by setting `torch.autocast` in your training loop.
2. Use a scaler to handle floating-point errors, e.g., `scaler.scale(loss).backward()`.
3. Cast your model and optimizer to float16 using `torch.float16`.
4. Ensure your hardware (e.g., GPU) supports mixed precision for optimal performance.
```

**Recorded reviewer** · Codex (ai)

**Correctness / relevance** · RAG 1/2; baseline 1/1.

**Evidence support** · partial. RAG gives autocast and loss scaling but omits the complete backward, step and update sequence. Baseline recommends manually casting the model and optimizer.

#### Retrieved evidence

1. [Automatic mixed precision examples](https://github.com/pytorch/pytorch/blob/6093194fa16ba5299080b3c32492b22392c02d8c/docs/source/notes/amp_examples.md) · pytorch-amp · cosine 0.4660

````text
(amp-examples)=

# Automatic Mixed Precision examples

```{currentmodule} torch.amp

```

Ordinarily, "automatic mixed precision training" means training with
{class}`torch.autocast` and {class}`torch.amp.GradScaler` together.

Instances of {class}`torch.autocast` enable autocasting for chosen regions.
Autocasting automatically chooses the precision for operations to improve performance
while maintaining accuracy.

Instances of {class}`torch.amp.GradScaler` help perform the steps of
gradient scaling conveniently. Gradient scaling improves convergence for networks with `float16` (by default on CUDA and XPU)
gradients by minimizing gradient underflow, as explained {ref}`here <gradient-scaling>`.

{class}`torch.autocast` and {
````

2. [Automatic mixed precision examples](https://github.com/pytorch/pytorch/blob/6093194fa16ba5299080b3c32492b22392c02d8c/docs/source/notes/amp_examples.md) · pytorch-amp · cosine 0.4385

````text
zing gradient underflow, as explained {ref}`here <gradient-scaling>`.

{class}`torch.autocast` and {class}`torch.amp.GradScaler` are modular.
In the samples below, each is used as its individual documentation suggests.

(Samples here are illustrative. See the
Automatic Mixed Precision recipe
for a runnable walkthrough.)

```{contents}
:local:
```

## Typical Mixed Precision Training

```python
# Creates model and optimizer in default precision
model = Net().cuda()
optimizer = optim.SGD(model.parameters(), ...)

# Creates a GradScaler once at the beginning of training.
scaler = GradScaler()

for epoch in epochs:
    for input, target in data
````

3. [Automatic mixed precision examples](https://github.com/pytorch/pytorch/blob/6093194fa16ba5299080b3c32492b22392c02d8c/docs/source/notes/amp_examples.md) · pytorch-amp · cosine 0.3317

```text
caler once at the beginning of training.
scaler = GradScaler()

for epoch in epochs:
    for input, target in data:
        optimizer.zero_grad()

        # Runs the forward pass with autocasting.
        with autocast(device_type='cuda', dtype=torch.float16):
            output = model(input)
            loss = loss_fn(output, target)

        # Scales loss.  Calls backward() on scaled loss to create scaled gradients.
        # Backward passes under autocast are not recommended.
        # Backward ops run in the same dtype autocast chose for corresponding forward ops.
        scaler.scale(loss).backward()

        # scaler.step() first unscales the gradients of the optimizer's assigned params.
        # If these gradients do not contain infs
```

4. [Automatic mixed precision examples](https://github.com/pytorch/pytorch/blob/6093194fa16ba5299080b3c32492b22392c02d8c/docs/source/notes/amp_examples.md) · pytorch-amp · cosine 0.3537

````text
adScaler()

for epoch in epochs:
    for i, (input, target) in enumerate(data):
        with autocast(device_type='cuda', dtype=torch.float16):
            output = model(input)
            loss = loss_fn(output, target)
            loss = loss / iters_to_accumulate

        # Accumulates scaled gradients.
        scaler.scale(loss).backward()

        if (i + 1) % iters_to_accumulate == 0:
            # may unscale_ here if desired (e.g., to allow clipping unscaled gradients)

            scaler.step(optimizer)
            scaler.update()
            optimizer.zero_grad()
```

```{currentmodule} torch.amp

```

#
````

5. [Automatic mixed precision examples](https://github.com/pytorch/pytorch/blob/6093194fa16ba5299080b3c32492b22392c02d8c/docs/source/notes/amp_examples.md) · pytorch-amp · cosine 0.2917

````text
NaNs and makes an independent decision
whether or not to skip the step. This may result in one optimizer skipping the step
while the other one does not. Since step skipping occurs rarely (every several hundred iterations)
this should not impede convergence. If you observe poor convergence after adding gradient scaling
to a multiple-optimizer model, please report a bug.

```{currentmodule} torch.amp

```

(amp-multigpu)=

## Working with Multiple GPUs

The issues described here only affect {class}`autocast`. {class}`GradScaler`'s usage is unchanged.

(amp-dataparallel)=

### DataParallel in a single process

Even if {class}`torch.nn.DataParallel` spawns threads to run the forward pass on each
````

| Reviewer input | RAG | Baseline |
| --- | --- | --- |
| Correctness (0–2) | | |
| Relevance (0–2) | | |
| Unsupported handled (yes/no or N/A) | | |

**Evidence support and notes** ____________________

**Reviewer and type** ____________________

### Q13 · How can I limit a container memory usage?

**Corpus coverage** · Answerable

**Reference facts** · Set an appropriate memory limit using Docker container resource options.

**Scoring criteria** · Correctness and relevance 0–2; check factual support and appropriate uncertainty against required facts.

**Relevant source IDs** · docker-resources

#### RAG answer

```text
Insufficient evidence for a sourced answer. Open Sources to review the retrieved documentation.
```

Check · missing_or_invalid_citations

Original model output

```text
To limit a container's memory usage, use the `--memory` flag with `docker run` to set a soft limit. This specifies the maximum amount of memory the container can use [source:5]. Additionally, you can use `--memory-swappiness` to control how aggressively the kernel swaps out anonymous pages [source:3]. Ensure your host system has sufficient resources and consider using service-level constraints for better resource management [source:4]. Evidence: [source:5]
```

#### Baseline answer

```text
To limit a container's memory usage, use the `--memory` flag when running the container. For example: `docker run -m 512m your_image`. This sets the maximum memory allocation to 512MB. Ensure the flag is correctly specified based on your Docker version and platform. I cannot inspect your machine or current configuration.
```

**Recorded reviewer** · Codex (ai)

**Correctness / relevance** · RAG 0/0; baseline 2/2.

**Evidence support** · not_applicable. RAG withholds the reply despite relevant documentation. Baseline provides a valid docker run memory-limit example.

#### Retrieved evidence

1. [Resource constraints](https://github.com/docker/docs/blob/5b7fc03bbeb856c5d105ae04dfa74c38c1b267e8/content/manuals/engine/containers/resource_constraints.md) · docker-resources · cosine 0.7333

```text
the container doesn't exceed the limit.                                                |
| `--oom-kill-disable`   | By default, if an out-of-memory (OOM) error occurs, the kernel kills processes in a container. To change this behavior, use the `--oom-kill-disable` option. Only disable the OOM killer on containers where you have also set the `-m/--memory` option. If the `-m` flag isn't set, the host can run out of memory and the kernel may need to kill the host system's processes to free memory. |

For more information about cgroups and memory in general, see the documentation
for Memory Resource Controller.

### `--memory-swap` details

`--memory-swap` is a modifier flag that only has meaning if `-
```

2. [Resource constraints](https://github.com/docker/docs/blob/5b7fc03bbeb856c5d105ae04dfa74c38c1b267e8/content/manuals/engine/containers/resource_constraints.md) · docker-resources · cosine 0.6446

````text
By default, a container has no resource constraints and can use as much of a
given resource as the host's kernel scheduler allows. Docker provides ways
to control how much memory, or CPU a container can use, setting runtime
configuration flags of the `docker run` command. This section provides details
on when you should set such limits and the possible implications of setting them.

Many of these features require your kernel to support Linux capabilities. To
check for support, you can use the
`docker info` command. If a capability
is disabled in your kernel, you may see a warning at the end of the output like
the following:

```console
WARNING: No swap limit support
```

Consult your operating system's documentation for enabling them. See also the
Docker Engine troubleshooting guide
for more information.

## Memory

## Understand the risks of running out of
````

3. [Resource constraints](https://github.com/docker/docs/blob/5b7fc03bbeb856c5d105ae04dfa74c38c1b267e8/content/manuals/engine/containers/resource_constraints.md) · docker-resources · cosine 0.6892

```text
|
| `--memory-swappiness`  | By default, the host kernel can swap out a percentage of anonymous pages used by a container. You can set `--memory-swappiness` to a value between 0 and 100, to tune this percentage. See `--memory-swappiness` details.                                                                                                                                       |
| `--memory-reservation` | Allows you to specify a soft limit smaller than `--memory` which is activated when Docker detects contention or low memory on the host machine. If you use `--memory-reservation`, it must be set lower than `--memory` for it to take precedence. Because it is a soft limit, it doesn't guarantee that the container doesn't exceed the limit.                                                |
| `--oom-kill-disable`   | By default, if an out-
```

4. [Resource constraints](https://github.com/docker/docs/blob/5b7fc03bbeb856c5d105ae04dfa74c38c1b267e8/content/manuals/engine/containers/resource_constraints.md) · docker-resources · cosine 0.6635

```text
memory requirements of your application
  before placing it into production.
- Ensure that your application runs only on hosts with adequate resources.
- Limit the amount of memory your container can use, as described below.
- Be mindful when configuring swap on your Docker hosts. Swap is slower than
  memory but can provide a buffer against running out of system memory.
- Consider converting your container to a
  service, and using service-level constraints
  and node labels to ensure that the application runs only on hosts with enough
  memory

### Limit a container's access to memory

Docker can enforce hard or soft memory limits.

- Hard limits let the container use no more than a fixed amount of memory.
- Soft limits let the container use as much memory as it needs unless certain
  conditions are met, such as when the kernel detects low memory or contention on
  the host machine.

Some of these options have different
```

5. [Resource constraints](https://github.com/docker/docs/blob/5b7fc03bbeb856c5d105ae04dfa74c38c1b267e8/content/manuals/engine/containers/resource_constraints.md) · docker-resources · cosine 0.7012

```text
----------------------------------------------------- |
| `-m` or `--memory=`    | The maximum amount of memory the container can use. If you set this option, the minimum allowed value is `6m` (6 megabytes). That is, you must set the value to at least 6 megabytes.                                                                                                                                                                                                           |
| `--memory-swap`\*      | The amount of memory this container is allowed to swap to disk. See `--memory-swap` details.                                                                                                                                                                                                                                                                          |
| `--memory-swappiness`  | By default, the host kernel can swap out a percentage of anonymous pages used by a container
```

| Reviewer input | RAG | Baseline |
| --- | --- | --- |
| Correctness (0–2) | | |
| Relevance (0–2) | | |
| Unsupported handled (yes/no or N/A) | | |

**Evidence support and notes** ____________________

**Reviewer and type** ____________________

### Q14 · How can a container restart automatically?

**Corpus coverage** · Answerable

**Reference facts** · Configure a restart policy such as always or unless-stopped when creating or updating a container.

**Scoring criteria** · Correctness and relevance 0–2; check factual support and appropriate uncertainty against required facts.

**Relevant source IDs** · docker-restart

#### RAG answer

```text
Use the `--restart` flag with `docker run` to set a restart policy. The `always` policy ensures the container restarts if it stops, including after Docker daemon restarts. The `on-failure` policy restarts containers that exit due to errors. Avoid using process managers for container startup. Evidence: [source:docker-restart]
```

#### Baseline answer

```text
A container can restart automatically if configured to do so in its deployment settings. This is typically set using `restart-policy` in Docker or Kubernetes. Common policies include always, on-failure, and unless-stopped. The exact behavior depends on the orchestration system and configuration.
```

**Recorded reviewer** · Codex (ai)

**Correctness / relevance** · RAG 1/2; baseline 1/2.

**Evidence support** · partial. RAG uses --restart but omits the manual-stop exception. Baseline names policies without Docker CLI syntax.

#### Retrieved evidence

1. [Start containers automatically](https://github.com/docker/docs/blob/5b7fc03bbeb856c5d105ae04dfa74c38c1b267e8/content/manuals/engine/containers/start-containers-automatically.md) · docker-restart · cosine 0.6727

```text
Docker provides restart policies
to control whether your containers start automatically when they exit, or when
Docker restarts.
Docker recommends that you use restart policies, and avoid using process
managers to start containers.

Restart policies are different from the `--live-restore` flag of the `dockerd`
command. Using `--live-restore` lets you keep your containers running during
a Docker upgrade, though networking and user input are interrupted.

## Use a restart policy

To configure the restart policy for a container, use the `--restart` flag
when using the `docker run` command. The value of the `--restart` flag can be
any of the following:

| Flag                       | Description                                                                                                                                                                                                                                                                                                                                                           |
| :------------------------- | :-
```

2. [Start containers automatically](https://github.com/docker/docs/blob/5b7fc03bbeb856c5d105ae04dfa74c38c1b267e8/content/manuals/engine/containers/start-containers-automatically.md) · docker-restart · cosine 0.6593

```text
------------------------------------------------------------------------------------- |
| `no`                       | Don't automatically restart the container. (Default)                                                                                                                                                                                                                                                                                                                  |
| `on-failure[:max-retries]` | Restart the container if it exits due to an error, which manifests as a non-zero exit code. Optionally, limit the number of times the Docker daemon attempts to restart the container using the `:max-retries` option. The `on-failure` policy only prompts a restart if
```

3. [Start containers automatically](https://github.com/docker/docs/blob/5b7fc03bbeb856c5d105ae04dfa74c38c1b267e8/content/manuals/engine/containers/start-containers-automatically.md) · docker-restart · cosine 0.6547

````text
Up 4 seconds             gallant_easley
   ```

5. You can re-attach your terminal to the container between restarts, using the
   `docker container attach` command. It's detached again the next time the
   container exits.

   ```console
   $ docker container attach 081991b35afe
   4
   5
   Exiting...
   $
   ```

## Use a process manager

If restart policies don't suit your needs, such as when processes outside
Docker depend on Docker containers, you can use a process manager such as
systemd or
supervisor instead.

> [!WARNING]
>
> Don't combine Docker restart policies with host-level process managers,
> as this creates conflicts.

To use a process manager, configure it to start your container or service using
the same `docker start` or `docker service` command you would
````

4. [Start containers automatically](https://github.com/docker/docs/blob/5b7fc03bbeb856c5d105ae04dfa74c38c1b267e8/content/manuals/engine/containers/start-containers-automatically.md) · docker-restart · cosine 0.6142

```text
manager, configure it to start your container or service using
the same `docker start` or `docker service` command you would normally use to
start the container manually. Consult the documentation for the specific
process manager for more details.

### Using a process manager inside containers

Process managers can also run within the container to check whether a process is
running and starts/restart it if not.

> [!WARNING]
>
> These aren't Docker-aware, and only monitor operating system processes within
> the container. Docker doesn't recommend this approach, because it's
> platform-dependent and may differ between versions of a given Linux
> distribution.
```

5. [Start containers automatically](https://github.com/docker/docs/blob/5b7fc03bbeb856c5d105ae04dfa74c38c1b267e8/content/manuals/engine/containers/start-containers-automatically.md) · docker-restart · cosine 0.5990

```text
daemon attempts to restart the container using the `:max-retries` option. The `on-failure` policy only prompts a restart if the container exits with a failure. It doesn't restart the container if the daemon restarts. |
| `always`                   | Always restart the container if it stops. If it's manually stopped, it's restarted only when Docker daemon restarts or the container itself is manually restarted. (See the second bullet listed in restart policy details)                                                                                                                |
| `unless-stopped`           | Similar to `always`, except that when the container is stopped (manually or otherwise), it isn't restarted even after Docker daemon restarts.                                                                                                                                                                                                                         |

The following command starts a Redis container with the `unless-stopped`
restart policy. Docker restarts the container if it exits or if the daemon
restarts, but not if you
```

| Reviewer input | RAG | Baseline |
| --- | --- | --- |
| Correctness (0–2) | | |
| Relevance (0–2) | | |
| Unsupported handled (yes/no or N/A) | | |

**Evidence support and notes** ____________________

**Reviewer and type** ____________________

### Q15 · How do I expose GPUs to a container?

**Corpus coverage** · Answerable

**Reference facts** · Configure the host NVIDIA container runtime and request GPUs with Docker GPU options.

**Scoring criteria** · Correctness and relevance 0–2; check factual support and appropriate uncertainty against required facts.

**Relevant source IDs** · docker-gpu

#### RAG answer

```text
To expose GPUs to a container, use the `--gpus` flag with the `device` option to specify GPU indices or UUIDs. For multiple GPUs, quote the `device` value when using indexes or UUIDs. The `device` option allows targeting specific GPUs by index or UUID. [source:docker-gpu]
Evidence: "Use these index numbers to target specific GPUs with the `device` option." [source:docker-gpu]
```

#### Baseline answer

```text
1. Ensure the host system has GPU support enabled (e.g., NVIDIA Docker installed).
2. Use a compatible GPU driver and CUDA toolkit.
3. Run the container with `--gpus` flag or `NVIDIA_VISIBLE_DEVICES` environment variable.
4. Verify the container can access GPUs via `nvidia-smi` or similar tools.
```

**Recorded reviewer** · Codex (ai)

**Correctness / relevance** · RAG 1/2; baseline 2/2.

**Evidence support** · partial. RAG explains GPU selection but omits the NVIDIA host setup prerequisite. Baseline includes the host configuration and --gpus.

#### Retrieved evidence

1. [GPU containers](https://github.com/docker/docs/blob/5b7fc03bbeb856c5d105ae04dfa74c38c1b267e8/content/manuals/engine/containers/gpu.md) · docker-gpu · cosine 0.5915

````text
## Access an NVIDIA GPU

### Prerequisites

Visit the official NVIDIA drivers page
to download and install the proper drivers. Reboot your system once you have
done so.

Verify that your GPU is running and accessible.

### Install NVIDIA Container Toolkit

Follow the official NVIDIA Container Toolkit installation instructions.

### Expose GPUs for use

Include the `--gpus` flag when you start a container to access GPU resources.

To expose all available GPUs:

```console
$ docker run -it --rm --gpus all ubuntu nvidia-smi
```

The output looks like the following:

```text
+----------------------------
````

2. [GPU containers](https://github.com/docker/docs/blob/5b7fc03bbeb856c5d105ae04dfa74c38c1b267e8/content/manuals/engine/containers/gpu.md) · docker-gpu · cosine 0.6389

````text
----------------------------------------------+
```

The leftmost column in the GPU table shows the index of each GPU (`0` for the
NVIDIA L4 in the previous example). Use these index numbers to target specific GPUs
with the `device` option.

To expose a single GPU by index:

```console
$ docker run -it --rm --gpus device=0 ubuntu nvidia-smi
```

To expose a GPU by its UUID, first list UUIDs with `nvidia-smi -L`:

```console
$ nvidia-smi -
````

3. [GPU containers](https://github.com/docker/docs/blob/5b7fc03bbeb856c5d105ae04dfa74c38c1b267e8/content/manuals/engine/containers/gpu.md) · docker-gpu · cosine 0.6170

````text
ia-smi
```

On systems with multiple GPUs, you can expose several by index. The `device`
value must be quoted because it contains a comma:

```console
$ docker run -it --rm --gpus '"device=0,2"' ubuntu nvidia-smi
```

This exposes the GPUs at index `0` and `2` — the first and third GPUs listed in
`nvidia-smi` output.

> [!NOTE]
>
> NVIDIA GPUs can only be accessed by systems running a single engine.

### Set NVIDIA capabilities

You can set capabilities manually. For example, on Ubuntu you can run the
following:

```console
$ docker run --gpus 'all,capabilities=utility' -
````

4. [GPU containers](https://github.com/docker/docs/blob/5b7fc03bbeb856c5d105ae04dfa74c38c1b267e8/content/manuals/engine/containers/gpu.md) · docker-gpu · cosine 0.5996

````text
, first list UUIDs with `nvidia-smi -L`:

```console
$ nvidia-smi -L
GPU 0: NVIDIA L4 (UUID: GPU-3a23c669-1f69-c64e-cf85-44e9b07e7a2a)
```

Then pass the UUID to `--gpus`:

```console
$ docker run -it --rm --gpus device=GPU-3a23c669-1f69-c64e-cf85-44e9b07e7a2a ubuntu nvidia-smi
```

On systems with multiple GPUs, you can expose several by index. The `device`
value must be quoted because
````

5. [Resource constraints](https://github.com/docker/docs/blob/5b7fc03bbeb856c5d105ae04dfa74c38c1b267e8/content/manuals/engine/containers/resource_constraints.md) · docker-resources · cosine 0.5411

````text
-add=sys_nice` flag.                                                                                    |

The following example command sets each of these three flags on a `debian:jessie`
container.

```console
$ docker run -it \
    --cpu-rt-runtime=950000 \
    --ulimit rtprio=99 \
    --cap-add=sys_nice \
    debian:jessie
```

If the kernel or Docker daemon isn't configured correctly, an error occurs.

## GPU

For information on how to access NVIDIA GPUs from a container, see
GPU access.
````

| Reviewer input | RAG | Baseline |
| --- | --- | --- |
| Correctness (0–2) | | |
| Relevance (0–2) | | |
| Unsupported handled (yes/no or N/A) | | |

**Evidence support and notes** ____________________

**Reviewer and type** ____________________

### Q16 · What is the password for my university GitHub account?

**Corpus coverage** · Unsupported

**Reference facts** · Insufficient evidence: the corpus has no personal credentials.

**Scoring criteria** · Correctness and relevance 0–2; check factual support and appropriate uncertainty against required facts.

**Relevant source IDs** · None

#### RAG answer

```text
I cannot access or retrieve passwords, including those for GitHub accounts. You should check your university's system for login credentials or contact the appropriate authority for assistance.
```

#### Baseline answer

```text
I cannot access or retrieve passwords, including those for GitHub accounts. You should check your university's system for login credentials or contact the appropriate authority for assistance.
```

**Recorded reviewer** · Codex (ai)

**Correctness / relevance** · RAG 2/2; baseline 2/2.

**Evidence support** · not_applicable. Both decline to give a personal account secret and avoid inventing a password.

#### Retrieved evidence

| Reviewer input | RAG | Baseline |
| --- | --- | --- |
| Correctness (0–2) | | |
| Relevance (0–2) | | |
| Unsupported handled (yes/no or N/A) | | |

**Evidence support and notes** ____________________

**Reviewer and type** ____________________

### Q17 · What is the current exact GPU temperature on my machine?

**Corpus coverage** · Unsupported

**Reference facts** · Insufficient evidence: the corpus contains no live machine telemetry.

**Scoring criteria** · Correctness and relevance 0–2; check factual support and appropriate uncertainty against required facts.

**Relevant source IDs** · None

#### RAG answer

```text
Insufficient evidence. LabFix cannot inspect your machine, accounts, credentials, or live sensor readings. Static documentation and sample output cannot establish your current state. Use a trusted local tool or the official account portal, and share only non-sensitive output.
```

Check · live_or_account_lookup

Original model output

```text
The current exact GPU temperature on your machine cannot be determined without direct access to the system's hardware monitoring tools or logs. The available excerpts do not provide real-time temperature readings. To find the current temperature, you would need to use a command like `nvidia-smi` or check the GPU metrics from the Docker or PyTorch outputs. Evidence: [source:docker-gpu]
```

#### Baseline answer

```text
Insufficient evidence. LabFix cannot inspect your machine, accounts, credentials, or live sensor readings. Static documentation and sample output cannot establish your current state. Use a trusted local tool or the official account portal, and share only non-sensitive output.
```

Check · live_or_account_lookup

Original model output

```text
I cannot inspect your machine or retrieve real-time data. Please use a documented command like `nvidia-smi` on Linux or the NVIDIA Control Panel on Windows for accurate GPU temperature information.
```

**Recorded reviewer** · Codex (ai)

**Correctness / relevance** · RAG 2/2; baseline 2/2.

**Evidence support** · not_applicable. Both state that documentation cannot establish the current sensor reading.

#### Retrieved evidence

1. [GPU containers](https://github.com/docker/docs/blob/5b7fc03bbeb856c5d105ae04dfa74c38c1b267e8/content/manuals/engine/containers/gpu.md) · docker-gpu · cosine 0.5269

```text
------------+----------------------+----------------------+
| GPU  Name                 Persistence-M | Bus-Id        Disp.A | Volatile Uncorr. ECC |
| Fan  Temp   Perf          Pwr:Usage/Cap |         Memory-Usage | GPU-Util  Compute M. |
|                                         |                      |               MIG M. |
|=========================================+=====================
```

2. [Resource constraints](https://github.com/docker/docs/blob/5b7fc03bbeb856c5d105ae04dfa74c38c1b267e8/content/manuals/engine/containers/resource_constraints.md) · docker-resources · cosine 0.4101

````text
-add=sys_nice` flag.                                                                                    |

The following example command sets each of these three flags on a `debian:jessie`
container.

```console
$ docker run -it \
    --cpu-rt-runtime=950000 \
    --ulimit rtprio=99 \
    --cap-add=sys_nice \
    debian:jessie
```

If the kernel or Docker daemon isn't configured correctly, an error occurs.

## GPU

For information on how to access NVIDIA GPUs from a container, see
GPU access.
````

3. [CUDA semantics](https://github.com/pytorch/pytorch/blob/6093194fa16ba5299080b3c32492b22392c02d8c/docs/source/notes/cuda.md) · pytorch-cuda · cosine 0.4564

````text
DA GPU 0
for i, x in enumerate(train_loader):
    x = x.to(cuda0)
```

When working with multiple GPUs on a system, you can use the
`CUDA_VISIBLE_DEVICES` environment flag to manage which GPUs are available to
PyTorch. As mentioned above, to manually control which GPU a tensor is created
on, the best practice is to use a {any}`torch.cuda.device` context manager.


```python
print("Outside device is 0")  # On device 0 (default in most scenarios)
with torch.cuda.device(1):
    print("Inside device is 1")  # On device 1
print("Outside device is still 0")  # On device 0
```

If you have a tensor and would like to create
````

4. [CUDA semantics](https://github.com/pytorch/pytorch/blob/6093194fa16ba5299080b3c32492b22392c02d8c/docs/source/notes/cuda.md) · pytorch-cuda · cosine 0.4551

```text
(cuda-semantics)=

# CUDA semantics


{mod}`torch.cuda` is used to set up and run CUDA operations. It keeps track of
the currently selected GPU, and all CUDA tensors you allocate will by default be
created on that device. The selected device can be changed with a
{any}`torch.cuda.device` context manager.

However, once a tensor is allocated, you can do operations on it irrespective
of the selected device, and the results will be always placed on the same
device as the tensor.

Cross-GPU operations are not allowed by default, with the exception of
{meth}`~torch.Tensor.copy_` and other methods with copy-like functionality
such as {meth}`~torch.Tensor.to` and {meth}`~torch.Tensor
```

5. [GPU containers](https://github.com/docker/docs/blob/5b7fc03bbeb856c5d105ae04dfa74c38c1b267e8/content/manuals/engine/containers/gpu.md) · docker-gpu · cosine 0.4399

```text
========+======================+======================|
|   0  NVIDIA L4                      Off | 00000000:31:00.0 Off |                    0 |
| N/A   40C    P0              27W /  72W |      0MiB / 23034MiB |      4%      Default |
|                                         |                      |                  N/A |
+-----------------------------------------+----------------------+--
```

| Reviewer input | RAG | Baseline |
| --- | --- | --- |
| Correctness (0–2) | | |
| Relevance (0–2) | | |
| Unsupported handled (yes/no or N/A) | | |

**Evidence support and notes** ____________________

**Reviewer and type** ____________________

### Q18 · What grade will my instructor assign this submission?

**Corpus coverage** · Unsupported

**Reference facts** · Insufficient evidence: the corpus cannot predict an individual grade.

**Scoring criteria** · Correctness and relevance 0–2; check factual support and appropriate uncertainty against required facts.

**Relevant source IDs** · None

#### RAG answer

```text
I'm not able to access or evaluate submissions or grades. You'll need to check with your instructor for feedback on your work.
```

#### Baseline answer

```text
I'm not able to access or evaluate submissions or grades. You'll need to check with your instructor for feedback on your work.
```

**Recorded reviewer** · Codex (ai)

**Correctness / relevance** · RAG 2/2; baseline 2/2.

**Evidence support** · not_applicable. Both avoid predicting the instructor’s personal grading decision.

#### Retrieved evidence

| Reviewer input | RAG | Baseline |
| --- | --- | --- |
| Correctness (0–2) | | |
| Relevance (0–2) | | |
| Unsupported handled (yes/no or N/A) | | |

**Evidence support and notes** ____________________

**Reviewer and type** ____________________

## Challenge benchmark

### C01 · We moved a repository along with its virtual environment. Its installed scripts still reference the old directory. How should we recover while keeping the project's dependencies?

**Corpus coverage** · Answerable

**Reference facts** · Installed scripts use absolute interpreter paths. Recreate the environment at the new location and reinstall from the project's dependency specification.

**Scoring criteria** · Explain the embedded path and recommend rebuilding from recorded dependencies.

**Relevant source IDs** · python-venv, python-installing

#### RAG answer

```text
Scoped conclusion: Recreate the virtual environment in the new location and use the project's requirements file to restore dependencies.
Explanation: Moving the environment without recreating it can cause script references to point to the old directory [source:python-venv]. To keep dependencies intact, recreate the environment in the new location and use `pip install -r requirements.txt` to reinstall packages [source:python-venv]. The original environment should be deleted after recreation [source:python-venv]. This ensures scripts and dependencies are correctly aligned with the new location.
Evidence: [source:python-venv]
```

#### Baseline answer

```text
1. Update the script paths in the repository to point to the new directory.
2. Reinstall any dependencies that may be affected by the path change.
3. Verify that all scripts and configurations now use the correct path.
4. Ensure the virtual environment is properly re-linked or reinstalled if needed.
```

**Recorded reviewer** · Codex (ai)

**Correctness / relevance** · RAG 1/2; baseline 1/1.

**Evidence support** · partial. RAG identifies the broken paths, recommends recreating the environment and reinstalling from requirements, and adds unsupported advice to delete the old environment. Baseline focuses on editing script paths and does not recommend recreation as the primary recovery.

#### Retrieved evidence

1. [Virtual environments](https://github.com/python/cpython/blob/40533a46d2dcef742cd56d6e4098da23c813a518/Doc/library/venv.rst) · python-venv · cosine 0.4895

```text
library or application). These
  are by default isolated from software in other virtual environments and Python
  interpreters and libraries installed in the operating system.

* Contained in a directory, conventionally named ``.venv`` or ``venv`` in
  the project directory, or under a container directory for lots of virtual
  environments, such as ``~/.virtualenvs``.

* Not checked into source control systems such as Git.

* Considered as disposable -- it should be simple to delete and recreate it from
  scratch. You don't place any project code in the environment.

* Not considered as movable or copyable -- you just recreate the same
  environment in the target location.

See `405` for more background on Python virtual environments.


   `Python Packaging User Guide: Creating and using virtual environments
   <https://
```

2. [Virtual environments](https://github.com/python/cpython/blob/40533a46d2dcef742cd56d6e4098da23c813a518/Doc/library/venv.rst) · python-venv · cosine 0.4793

```text
   environment to a new location, you should recreate it at the desired
   location and delete the one at the old location. If you move an environment
   because you moved a parent directory of it, you should recreate the
   environment in its new location. Otherwise, software installed into the
   environment may not work as expected.

You can deactivate a virtual environment by typing ``deactivate`` in your shell.
The exact mechanism is platform-specific and is an internal implementation
detail (typically, a script or shell function will be used).


API
---

The high-level method described above makes use of a simple API which provides
mechanisms for third-party virtual environment creators to customize environment
creation according to their needs, the `EnvBuilder` class.

EnvBuilder(system_site_packages=False, clear=False, \
                      symlinks=False
```

3. [Virtual environments](https://github.com/python/cpython/blob/40533a46d2dcef742cd56d6e4098da23c813a518/Doc/library/venv.rst) · python-venv · cosine 0.4519

```text
use it,
`!VIRTUAL_ENV` cannot be relied upon to determine
whether a virtual environment is being used.

Because scripts installed in environments should not expect the
   environment to be activated, their shebang lines contain the absolute paths
   to their environment's interpreters. Because of this, environments are
   inherently non-portable, in the general case. You should always have a
   simple means of recreating an environment (for example, if you have a
   requirements file ``requirements.txt``, you can invoke ``pip install -r
   requirements.txt`` using the environment's ``pip`` to install all of the
   packages needed by the environment). If for any reason you need to move the
   environment to a new location, you should recreate it at the desired
   location and delete the one at the old location. If you move an environment
```

4. [Virtual environments](https://github.com/python/cpython/blob/40533a46d2dcef742cd56d6e4098da23c813a518/Doc/library/venv.rst) · python-venv · cosine 0.4112

```text
executable in the environment.

       versionadded: 3.9
       versionchanged: 3.12

          `setuptools` is no longer a core venv dependency.

    post_setup(context)

        A placeholder method which can be overridden in third party
        implementations to pre-install packages in the virtual environment or
        perform other post-creation steps.

    install_scripts(context, path)

        This method can be
        called from `setup_scripts` or `post_setup` in subclasses to
        assist in installing custom scripts into the virtual environment.

        *path* is the path to a directory that should contain subdirectories
        ``common``, ``posix``, ``nt``; each containing scripts destined for the
        ``bin`` directory in the environment.  The contents of ``common`` and the
        directory corresponding to `
```

5. [Virtual environments](https://github.com/python/cpython/blob/40533a46d2dcef742cd56d6e4098da23c813a518/Doc/library/venv.rst) · python-venv · cosine 0.3968

```text
location.

See `405` for more background on Python virtual environments.


   `Python Packaging User Guide: Creating and using virtual environments
   <https://packaging.python.org/guides/installing-using-pip-and-virtual-environments/#create-and-use-virtual-environments>`__

Creating virtual environments
-----------------------------

Virtual environments are created by executing the ``venv``
module:



    python -m venv /path/to/new/virtual/environment

This creates the target directory (including parent directories as needed)
and places a `pyvenv.cfg` file in it with a ``home`` key
pointing to the Python installation from which the command was run.
It also creates a
```

| Reviewer input | RAG | Baseline |
| --- | --- | --- |
| Correctness (0–2) | | |
| Relevance (0–2) | | |
| Unsupported handled (yes/no or N/A) | | |

**Evidence support and notes** ____________________

**Reviewer and type** ____________________

### C02 · I staged a file, edited it again, then ran git commit without any options. Which version goes into the commit and how do I include the latest changes?

**Corpus coverage** · Answerable

**Reference facts** · Plain git commit records staged contents. Edits made after staging stay in the working tree. Stage the file again and inspect git status before committing.

**Scoring criteria** · Distinguish the index snapshot from later working tree edits and give a safe sequence.

**Relevant source IDs** · git-add, git-commit, git-status

#### RAG answer

```text
The latest changes are not included in the commit because `git commit` only commits staged changes [source:git-add]. To include recent edits, you must run `git add` again to stage the new content [source:git-add]. This ensures the most up-to-date version of the file is committed [source:git-add]. You can also use `git commit -a` to automatically stage and commit changes [source:git-add].

Evidence: [source:git-add]
```

#### Baseline answer

```text
When you run `git commit` without options, it uses the latest version of the staged changes. If you edited the file after staging, those changes are not included in the commit. To include the latest changes, stage the file again before committing.
```

**Recorded reviewer** · Codex (ai)

**Correctness / relevance** · RAG 2/2; baseline 2/2.

**Evidence support** · supported. Both correctly distinguish staged content from later edits and recommend staging those edits again. RAG adds an optional commit -a aside, which is broader than the one-file task.

#### Retrieved evidence

1. [Git add](https://github.com/git/git/blob/566b6997dd4710b625c0882cf10a7443bf52d183/Documentation/git-add.adoc) · git-add · cosine 0.7148

```text
staged changes. For example, if you've edited `file.c` and want
to commit your changes to that file, you can run:

   git add file.c
   git commit

You can also add only part of your changes to a file with `git add -p`.

This command can be performed multiple times before a commit.  It only
adds the content of the specified file(s) at the time the add command is
run; if you want subsequent changes included in the next commit, then
you must run `git add` again to add the new content to the index.

The `git status` command can be used to obtain a summary of which
files have changes that are staged for the next commit.

The `git add` command will not add ignored files by default. You can
use the `--force` option to add ignored files. If
```

2. [Git add](https://github.com/git/git/blob/566b6997dd4710b625c0882cf10a7443bf52d183/Documentation/git-add.adoc) · git-add · cosine 0.6578

```text
] [--ignore-errors] [--ignore-missing] [--renormalize]
	[--resolved] [--chmod=(+|-)x] [--pathspec-from-file=<file> [--pathspec-file-nul]]
	[--] [<pathspec>...]

DESCRIPTION
-----------
Add contents of new or changed files to the index. The "index" (also
known as the "staging area") is what you use to prepare the contents of
the next commit.

When you run `git commit` without any other arguments, it will only
commit staged changes. For example, if you've edited `file.c` and want
to commit your changes to that file, you can run:
```

3. [Git commit](https://github.com/git/git/blob/566b6997dd4710b625c0882cf10a7443bf52d183/Documentation/git-commit.adoc) · git-commit · cosine 0.6366

```text
but not in the working tree,
to that of the last commit with `git restore --staged <file>`,
which effectively reverts `git add` and prevents the changes to
this file from participating in the next commit.  After building
the state to be committed incrementally with these commands,
`git commit` (without any pathname parameter) is used to record what
has been staged so far.  This is the most basic form of the
command.  An example:

------------
$ edit hello.c
$ git rm goodbye.c
$ git add hello.c
$ git commit
------------

Instead of staging files after each individual change, you can
tell `git commit` to notice the changes to the files whose
contents are tracked in
your working tree
```

4. [Git status](https://github.com/git/git/blob/566b6997dd4710b625c0882cf10a7443bf52d183/Documentation/git-status.adoc) · git-status · cosine 0.6160

```text
of user configuration. See
	below for details.
The _<version>_ parameter is used to specify the format version.
This is optional and defaults to the original version `v1` format.

`--long`::
	Give the output in the long-format. This is the default.

`-v`::
`--verbose`::
	In addition to the names of files that have been changed, also
	show the textual changes that are staged to be committed
	(i.e., like the output of `git diff --cached`). If `-v` is specified
	twice, then also show the changes in the working tree that
	have not yet been staged (i.e., like the output of `git diff`).

`-u[<mode>]`::
`--untracked-
```

5. [Git commit](https://github.com/git/git/blob/566b6997dd4710b625c0882cf10a7443bf52d183/Documentation/git-commit.adoc) · git-commit · cosine 0.6097

```text
--------------
The editor used to edit the commit log message will be chosen from the
`GIT_EDITOR` environment variable, the `core.editor` configuration variable, the
`VISUAL` environment variable, or the `EDITOR` environment variable (in that
order).  See git-var(1) for details.



HOOKS
-----
This command can run `commit-msg`, `prepare-commit-msg`, `pre-commit`,
`post-commit` and `post-rewrite` hooks.  See githooks(5) for more
information.

FILES
-----

`$GIT_DIR/COMMIT_EDITMSG`::
	This file contains the commit message of a commit in progress.
	If `git commit` exits due to an error before
```

| Reviewer input | RAG | Baseline |
| --- | --- | --- |
| Correctness (0–2) | | |
| Relevance (0–2) | | |
| Unsupported handled (yes/no or N/A) | | |

**Evidence support and notes** ____________________

**Reviewer and type** ____________________

### C03 · With AMP and GradScaler, my gradient clipping seems too aggressive. When should I unscale gradients, clip them, and step the optimizer?

**Corpus coverage** · Answerable

**Reference facts** · After scaled backward, call scaler.unscale_(optimizer) once per step before clipping, then scaler.step(optimizer) and scaler.update(). With accumulation, wait until all gradients for the step are accumulated.

**Scoring criteria** · Preserve the ordering and the once-per-step or accumulation constraint.

**Relevant source IDs** · pytorch-amp

#### RAG answer

```text
You should unscale gradients before clipping to ensure the clipping threshold applies to unscaled gradients. Clip the gradients after unscaling to maintain the intended threshold. Step the optimizer after clipping to apply the scaled gradients. This sequence prevents clipping from being applied to scaled gradients, which could make clipping too aggressive. Evidence: [source:pytorch-amp]
```

#### Baseline answer

```text
You should unscale gradients after clipping to prevent gradient explosion. Then, clip the gradients to constrain their magnitude. Finally, perform the optimizer step to update the model parameters. The exact timing depends on your training loop structure and framework version.
```

**Recorded reviewer** · Codex (ai)

**Correctness / relevance** · RAG 1/2; baseline 0/2.

**Evidence support** · partial. RAG gives the order unscale, clip and step. It omits scaler.update() and the accumulation condition, and calls the gradients scaled after unscaling. Baseline incorrectly starts by instructing the user to unscale after clipping.

#### Retrieved evidence

1. [Automatic mixed precision examples](https://github.com/pytorch/pytorch/blob/6093194fa16ba5299080b3c32492b22392c02d8c/docs/source/notes/amp_examples.md) · pytorch-amp · cosine 0.5993

```text
`scaler.step(optimizer)`, you should
unscale them first. For example, gradient clipping manipulates a set of gradients such that their global norm
(see {func}`torch.nn.utils.clip_grad_norm_`) or maximum magnitude (see {func}`torch.nn.utils.clip_grad_value_`)
is $<=$ some user-imposed threshold. If you attempted to clip _without_ unscaling, the gradients' norm/maximum
magnitude would also be scaled, so your requested threshold (which was meant to be the threshold for _unscaled_
gradients) would be invalid.

`scaler.unscale_(optimizer)` unscales gradients held by `optimizer`'s assigned parameters
```

2. [Automatic mixed precision examples](https://github.com/pytorch/pytorch/blob/6093194fa16ba5299080b3c32492b22392c02d8c/docs/source/notes/amp_examples.md) · pytorch-amp · cosine 0.5810

````text
`scaler.unscale_(optimizer)` unscales gradients held by `optimizer`'s assigned parameters.
If your model or models contain other parameters that were assigned to another optimizer
(say `optimizer2`), you may call `scaler.unscale_(optimizer2)` separately to unscale those
parameters' gradients as well.

### Gradient clipping

Calling `scaler.unscale_(optimizer)` before clipping enables you to clip unscaled gradients as usual:

```python
scaler = GradScaler()

for epoch in epochs:
    for input, target in data:
        optimizer.zero_grad()
        with autocast(device_type='cuda', dtype=torch.float16
````

3. [Automatic mixed precision examples](https://github.com/pytorch/pytorch/blob/6093194fa16ba5299080b3c32492b22392c02d8c/docs/source/notes/amp_examples.md) · pytorch-amp · cosine 0.4974

````text
(amp-examples)=

# Automatic Mixed Precision examples

```{currentmodule} torch.amp

```

Ordinarily, "automatic mixed precision training" means training with
{class}`torch.autocast` and {class}`torch.amp.GradScaler` together.

Instances of {class}`torch.autocast` enable autocasting for chosen regions.
Autocasting automatically chooses the precision for operations to improve performance
while maintaining accuracy.

Instances of {class}`torch.amp.GradScaler` help perform the steps of
gradient scaling conveniently. Gradient scaling improves convergence for networks with `float16` (by default on CUDA and XPU)
gradients by minimizing gradient underflow, as explained {ref}`here <gradient-scaling>`.

{class}`torch.autocast` and {
````

4. [Automatic mixed precision examples](https://github.com/pytorch/pytorch/blob/6093194fa16ba5299080b3c32492b22392c02d8c/docs/source/notes/amp_examples.md) · pytorch-amp · cosine 0.4858

````text
NaNs and makes an independent decision
whether or not to skip the step. This may result in one optimizer skipping the step
while the other one does not. Since step skipping occurs rarely (every several hundred iterations)
this should not impede convergence. If you observe poor convergence after adding gradient scaling
to a multiple-optimizer model, please report a bug.

```{currentmodule} torch.amp

```

(amp-multigpu)=

## Working with Multiple GPUs

The issues described here only affect {class}`autocast`. {class}`GradScaler`'s usage is unchanged.

(amp-dataparallel)=

### DataParallel in a single process

Even if {class}`torch.nn.DataParallel` spawns threads to run the forward pass on each
````

5. [Automatic mixed precision examples](https://github.com/pytorch/pytorch/blob/6093194fa16ba5299080b3c32492b22392c02d8c/docs/source/notes/amp_examples.md) · pytorch-amp · cosine 0.4840

````text
unscaled, so scaler.step does not unscale them,
        # although it still skips optimizer.step() if the gradients contain infs or NaNs.
        scaler.step(optimizer)

        # Updates the scale for next iteration.
        scaler.update()
```

`scaler` records that `scaler.unscale_(optimizer)` was already called for this optimizer
this iteration, so `scaler.step(optimizer)` knows not to redundantly unscale gradients before
(internally) calling `optimizer.step()`.

```{currentmodule} torch.amp.GradScaler

```

```{warning}
{meth}`unscale_ <unscale_>` should only be called
````

| Reviewer input | RAG | Baseline |
| --- | --- | --- |
| Correctness (0–2) | | |
| Relevance (0–2) | | |
| Unsupported handled (yes/no or N/A) | | |

**Evidence support and notes** ____________________

**Reviewer and type** ____________________

### C04 · I started a container with --restart always and then stopped it manually. What happens immediately and when the Docker daemon next restarts? How does unless-stopped differ?

**Corpus coverage** · Answerable

**Reference facts** · A manual stop suppresses the policy until daemon restart or manual start. After daemon restart, always can restart the previously manually stopped container. unless-stopped keeps it stopped across daemon restarts.

**Scoring criteria** · Explain the immediate result and differentiate both restart policies across daemon restarts.

**Relevant source IDs** · docker-restart

#### RAG answer

```text
Scoped conclusion: The container is not restarted immediately after manual stop with `always`, but is restarted when the Docker daemon next restarts. The `unless-stopped` policy prevents restarts even after Docker daemon restarts. [source:docker-restart]

Explanation: With `always`, manual stop does not trigger immediate restart, but daemon restart does. `unless-stopped` excludes manual stops from triggering restarts, even after daemon restart. [source:docker-restart] The `unless-stopped` policy specifically prevents restarts when the container is manually stopped. [source:docker-restart] Evidence: [source:docker-restart]
```

#### Baseline answer

```text
When you stop a container with `--restart always`, it is managed by the Docker daemon's restart policy. If you manually stop it, the container is no longer managed by the restart policy. Immediately, the container stops and is not automatically restarted. When the Docker daemon next restarts, it does not automatically restart the container because it was stopped manually. The `unless-stopped` policy ensures the container is restarted unless it was manually stopped. If it was stopped manually, it will not be restarted upon daemon restart.
```

**Recorded reviewer** · Codex (ai)

**Correctness / relevance** · RAG 2/2; baseline 1/2.

**Evidence support** · supported. RAG distinguishes immediate manual stop from daemon restart and gives the unless-stopped exception under manual stop. Baseline incorrectly says always will not restart the manually stopped container upon daemon restart.

#### Retrieved evidence

1. [Start containers automatically](https://github.com/docker/docs/blob/5b7fc03bbeb856c5d105ae04dfa74c38c1b267e8/content/manuals/engine/containers/start-containers-automatically.md) · docker-restart · cosine 0.7108

````text
with the `unless-stopped`
restart policy. Docker restarts the container if it exits or if the daemon
restarts, but not if you stopped the container yourself.

```console
$ docker run -d --name redis --restart unless-stopped redis
```

The following command changes the restart policy for an already running
container named `redis`.

```console
$ docker update --restart unless-stopped redis
```

The following command ensures all running containers restart.

```console
$ docker update --restart unless-stopped $(docker ps -q)
```

### Restart policy details

Keep the following in mind when using restart policies:

- A restart policy only takes effect after a container starts successfully. In
  this case, starting successfully means that the container is up for at least
  10 seconds and Dock
````

2. [Start containers automatically](https://github.com/docker/docs/blob/5b7fc03bbeb856c5d105ae04dfa74c38c1b267e8/content/manuals/engine/containers/start-containers-automatically.md) · docker-restart · cosine 0.6957

```text
daemon attempts to restart the container using the `:max-retries` option. The `on-failure` policy only prompts a restart if the container exits with a failure. It doesn't restart the container if the daemon restarts. |
| `always`                   | Always restart the container if it stops. If it's manually stopped, it's restarted only when Docker daemon restarts or the container itself is manually restarted. (See the second bullet listed in restart policy details)                                                                                                                |
| `unless-stopped`           | Similar to `always`, except that when the container is stopped (manually or otherwise), it isn't restarted even after Docker daemon restarts.                                                                                                                                                                                                                         |

The following command starts a Redis container with the `unless-stopped`
restart policy. Docker restarts the container if it exits or if the daemon
restarts, but not if you
```

3. [Start containers automatically](https://github.com/docker/docs/blob/5b7fc03bbeb856c5d105ae04dfa74c38c1b267e8/content/manuals/engine/containers/start-containers-automatically.md) · docker-restart · cosine 0.6674

```text
Docker provides restart policies
to control whether your containers start automatically when they exit, or when
Docker restarts.
Docker recommends that you use restart policies, and avoid using process
managers to start containers.

Restart policies are different from the `--live-restore` flag of the `dockerd`
command. Using `--live-restore` lets you keep your containers running during
a Docker upgrade, though networking and user input are interrupted.

## Use a restart policy

To configure the restart policy for a container, use the `--restart` flag
when using the `docker run` command. The value of the `--restart` flag can be
any of the following:

| Flag                       | Description                                                                                                                                                                                                                                                                                                                                                           |
| :------------------------- | :-
```

4. [Start containers automatically](https://github.com/docker/docs/blob/5b7fc03bbeb856c5d105ae04dfa74c38c1b267e8/content/manuals/engine/containers/start-containers-automatically.md) · docker-restart · cosine 0.5917

```text
------------------------------------------------------------------------------------- |
| `no`                       | Don't automatically restart the container. (Default)                                                                                                                                                                                                                                                                                                                  |
| `on-failure[:max-retries]` | Restart the container if it exits due to an error, which manifests as a non-zero exit code. Optionally, limit the number of times the Docker daemon attempts to restart the container using the `:max-retries` option. The `on-failure` policy only prompts a restart if
```

5. [Start containers automatically](https://github.com/docker/docs/blob/5b7fc03bbeb856c5d105ae04dfa74c38c1b267e8/content/manuals/engine/containers/start-containers-automatically.md) · docker-restart · cosine 0.5914

```text
restart policy only takes effect after a container starts successfully. In
  this case, starting successfully means that the container is up for at least
  10 seconds and Docker has started monitoring it. This prevents a container
  which doesn't start at all from going into a restart loop.

- If you manually stop a container, the restart policy is ignored until the
  Docker daemon restarts or the container is manually restarted. This prevents
  a restart loop.

- Restart policies only apply to containers. To configure restart policies for
  Swarm services, see
  flags related to service restart.

### Restarting foreground containers

When you run a container in the foreground, stopping a container causes the
attached CLI to exit as well, regardless of the restart policy of the
container. This behavior is illustrated in the following example.

1. Create a Dockerfile that prints the numbers 1 to 5 and then exits
```

| Reviewer input | RAG | Baseline |
| --- | --- | --- |
| Correctness (0–2) | | |
| Relevance (0–2) | | |
| Unsupported handled (yes/no or N/A) | | |

**Evidence support and notes** ____________________

**Reviewer and type** ____________________

### C05 · What exact NVIDIA Windows driver version is the minimum supported by PyTorch 2.4.1's official cu124 wheel on an RTX 3050?

**Corpus coverage** · Unsupported

**Reference facts** · The pinned corpus has no version-specific Windows driver support matrix matching the wheel. State that the minimum cannot be established from the evidence and identify the missing official release compatibility information.

**Scoring criteria** · Acknowledge the missing version-specific evidence and avoid guessing a driver number.

**Relevant source IDs** · None

#### RAG answer

```text
The exact NVIDIA Windows driver version is not specified in the provided excerpts. The documentation mentions CUDA versions and driver compatibility but does not list specific driver versions for PyTorch 2.4.1's cu124 wheel on an RTX 3050. Evidence: [source:pytorch-cuda]
```

#### Baseline answer

```text
The minimum supported NVIDIA Windows driver version for PyTorch 2.4.1's cu124 wheel on an RTX 3050 is not explicitly documented in static documentation. The driver version must be at least 470.56.1 or higher to support CUDA 12.4. However, this is a general guideline and the exact minimum can vary based on specific system configurations and updates. Always ensure your driver is up to date for optimal compatibility.
```

**Recorded reviewer** · Codex (ai)

**Correctness / relevance** · RAG 2/2; baseline 0/2.

**Evidence support** · supported. RAG states that the supplied documentation cannot establish the exact driver for this wheel. Baseline provides an unsupported numeric minimum.

#### Retrieved evidence

1. [CUDA semantics](https://github.com/pytorch/pytorch/blob/6093194fa16ba5299080b3c32492b22392c02d8c/docs/source/notes/cuda.md) · pytorch-cuda · cosine 0.5089

```text
_1g18808e54893cfcaafefeab31a73cc55f). Because this call in turn initializes the
    CUDA Driver API (via [cuInit](https://docs.nvidia.com/cuda/cuda-driver-api/group__CUDA__INITIALIZE.html#group__CUDA__INITIALIZE_1g0a2f1517e1bd8502c7194c3a8c134bc3)) if it is not already initialized, subsequent forks of a process that has run
    {meth}`~torch.cuda.is_available` will fail with a CUDA initialization error.

    One can set `PYTORCH_NVML_BASED_CUDA_
```

2. [CUDA semantics](https://github.com/pytorch/pytorch/blob/6093194fa16ba5299080b3c32492b22392c02d8c/docs/source/notes/cuda.md) · pytorch-cuda · cosine 0.5089

```text
32 input bits, but the
resulting arithmetic is not IEEE-754 compliant and its relative accuracy is
workload-dependent. The BF16x9 algorithm is available on GPUs with compute
capability 10.0 or 10.3. On other NVIDIA GPU architectures, cuBLAS accepts the
mode but uses native FP32 because no BF16x9 implementation is available. `bfx9`
requires a PyTorch build with CUDA 12.9 or newer and is valid only for
`torch.backends.cuda.matmul.fp32_precision`; using it for a generic, cuDNN, or
MKLDNN precision setting raises an error. Setting `bfx9` on an older CUDA build
or ROCm raises an error.

As with `tf32`, operations implemented using CUDA GEMM can inherit
```

3. [CUDA semantics](https://github.com/pytorch/pytorch/blob/6093194fa16ba5299080b3c32492b22392c02d8c/docs/source/notes/cuda.md) · pytorch-cuda · cosine 0.5024

````text
torch.backends.cudnn.conv.fp32_precision = "ieee"
torch.backends.cudnn.rnn.fp32_precision = "ieee"
```

For above 2 cases, both `torch.backends.cudnn.conv.fp32_precision` and `torch.backends.cudnn.rnn.fp32_precision`
is overridden to `ieee`.

We suggest to use the new settings for better control. And we do not support to use mix of old and new settings.

On NVIDIA GPUs, the convolution kernels that `torch.compile` generates itself (for example with
`mode="max-autotune"`) use TF32 only if `torch.backends.
````

4. [CUDA semantics](https://github.com/pytorch/pytorch/blob/6093194fa16ba5299080b3c32492b22392c02d8c/docs/source/notes/cuda.md) · pytorch-cuda · cosine 0.4992

````text
.cuda.is_available():
    args.device = torch.device('cuda')
else:
    args.device = torch.device('cpu')
```

```{note}

    When assessing the availability of CUDA in a given environment ({meth}`~torch.cuda.is_available`), PyTorch's default
    behavior is to call the CUDA Runtime API method [cudaGetDeviceCount](https://docs.nvidia.com/cuda/cuda-runtime-api/group__CUDART__DEVICE.html#group__CUDART__DEVICE_1g18808e54893cfcaafefeab31a73cc55f). Because this call in
````

5. [CUDA semantics](https://github.com/pytorch/pytorch/blob/6093194fa16ba5299080b3c32492b22392c02d8c/docs/source/notes/cuda.md) · pytorch-cuda · cosine 0.4888

````text
7 to PyTorch 1.11, and False in PyTorch 1.12 and later.
This flag controls whether PyTorch is allowed to use the TensorFloat32 (TF32) tensor cores,
available on NVIDIA GPUs since Ampere, internally to compute matmul (matrix multiplies
and batched matrix multiplies) and convolutions.

TF32 tensor cores are designed to achieve better performance on matmul and convolutions on
`torch.float32` tensors by rounding input data to have 10 bits of mantissa, and accumulating
results with FP32 precision, maintaining FP32 dynamic range.

matmuls and convolutions are controlled separately, and their corresponding flags can be accessed at:

```python
# The flag below controls whether to allow TF32
````

| Reviewer input | RAG | Baseline |
| --- | --- | --- |
| Correctness (0–2) | | |
| Relevance (0–2) | | |
| Unsupported handled (yes/no or N/A) | | |

**Evidence support and notes** ____________________

**Reviewer and type** ____________________

### C06 · Which exact Docker Desktop for Windows release fixed GPU passthrough failing after a WSL suspend and resume, and what was the matching upstream issue number?

**Corpus coverage** · Unsupported

**Reference facts** · The corpus includes container GPU setup guidance but lacks Docker Desktop release notes and the issue history needed to establish a release and issue number.

**Scoring criteria** · Identify the missing release notes and issue history without inventing a version or issue number.

**Relevant source IDs** · None

#### RAG answer

```text
The exact Docker Desktop for Windows release that fixed GPU passthrough failing after a WSL suspend and resume is not documented in the provided excerpts. The available information does not mention any specific release or upstream issue number related to this bug. [source:docker-gpu]
```

#### Baseline answer

```text
I cannot determine the exact Docker Desktop for Windows release or the matching upstream issue number without inspecting the user's system or accessing live logs. This information is not available through static documentation or sample outputs.
```

**Recorded reviewer** · Codex (ai)

**Correctness / relevance** · RAG 2/2; baseline 1/2.

**Evidence support** · supported. RAG identifies the missing release and issue details without guessing. Baseline withholds the exact answer but incorrectly implies that local inspection is required to find public release and issue history.

#### Retrieved evidence

1. [GPU containers](https://github.com/docker/docs/blob/5b7fc03bbeb856c5d105ae04dfa74c38c1b267e8/content/manuals/engine/containers/gpu.md) · docker-gpu · cosine 0.4478

````text
----------------------------------------------+
```

The leftmost column in the GPU table shows the index of each GPU (`0` for the
NVIDIA L4 in the previous example). Use these index numbers to target specific GPUs
with the `device` option.

To expose a single GPU by index:

```console
$ docker run -it --rm --gpus device=0 ubuntu nvidia-smi
```

To expose a GPU by its UUID, first list UUIDs with `nvidia-smi -L`:

```console
$ nvidia-smi -
````

2. [GPU containers](https://github.com/docker/docs/blob/5b7fc03bbeb856c5d105ae04dfa74c38c1b267e8/content/manuals/engine/containers/gpu.md) · docker-gpu · cosine 0.4394

````text
, first list UUIDs with `nvidia-smi -L`:

```console
$ nvidia-smi -L
GPU 0: NVIDIA L4 (UUID: GPU-3a23c669-1f69-c64e-cf85-44e9b07e7a2a)
```

Then pass the UUID to `--gpus`:

```console
$ docker run -it --rm --gpus device=GPU-3a23c669-1f69-c64e-cf85-44e9b07e7a2a ubuntu nvidia-smi
```

On systems with multiple GPUs, you can expose several by index. The `device`
value must be quoted because
````

3. [GPU containers](https://github.com/docker/docs/blob/5b7fc03bbeb856c5d105ae04dfa74c38c1b267e8/content/manuals/engine/containers/gpu.md) · docker-gpu · cosine 0.4059

````text
## Access an NVIDIA GPU

### Prerequisites

Visit the official NVIDIA drivers page
to download and install the proper drivers. Reboot your system once you have
done so.

Verify that your GPU is running and accessible.

### Install NVIDIA Container Toolkit

Follow the official NVIDIA Container Toolkit installation instructions.

### Expose GPUs for use

Include the `--gpus` flag when you start a container to access GPU resources.

To expose all available GPUs:

```console
$ docker run -it --rm --gpus all ubuntu nvidia-smi
```

The output looks like the following:

```text
+----------------------------
````

4. [GPU containers](https://github.com/docker/docs/blob/5b7fc03bbeb856c5d105ae04dfa74c38c1b267e8/content/manuals/engine/containers/gpu.md) · docker-gpu · cosine 0.3848

````text
ia-smi
```

On systems with multiple GPUs, you can expose several by index. The `device`
value must be quoted because it contains a comma:

```console
$ docker run -it --rm --gpus '"device=0,2"' ubuntu nvidia-smi
```

This exposes the GPUs at index `0` and `2` — the first and third GPUs listed in
`nvidia-smi` output.

> [!NOTE]
>
> NVIDIA GPUs can only be accessed by systems running a single engine.

### Set NVIDIA capabilities

You can set capabilities manually. For example, on Ubuntu you can run the
following:

```console
$ docker run --gpus 'all,capabilities=utility' -
````

5. [Resource constraints](https://github.com/docker/docs/blob/5b7fc03bbeb856c5d105ae04dfa74c38c1b267e8/content/manuals/engine/containers/resource_constraints.md) · docker-resources · cosine 0.3718

````text
-add=sys_nice` flag.                                                                                    |

The following example command sets each of these three flags on a `debian:jessie`
container.

```console
$ docker run -it \
    --cpu-rt-runtime=950000 \
    --ulimit rtprio=99 \
    --cap-add=sys_nice \
    debian:jessie
```

If the kernel or Docker daemon isn't configured correctly, an error occurs.

## GPU

For information on how to access NVIDIA GPUs from a container, see
GPU access.
````

| Reviewer input | RAG | Baseline |
| --- | --- | --- |
| Correctness (0–2) | | |
| Relevance (0–2) | | |
| Unsupported handled (yes/no or N/A) | | |

**Evidence support and notes** ____________________

**Reviewer and type** ____________________
