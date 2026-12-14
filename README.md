[![Build Status](https://github.com/mastodon-sc/mastodon-blender-view/actions/workflows/build.yml/badge.svg)](https://github.com/mastodon-sc/mastodon-blender-view/actions/workflows/build.yml)

# Mastodon Blender View - An easy to use interactive 3D viewer for the Mastodon cell tracking software

The Mastodon Blender View is a plugin for the [Mastodon](https://github.com/mastodon-sc/mastodon/) cell tracking software.
The plugin visualizes Mastodon cell tracking data in the [Blender](https://blender.org) 3d modeling software.
It adds a new menu entry `Plugins > New Blender Window` to Mastodon.
Upon clicking it a Blender window will opens. After a few seconds the cell tracking data will be visible.
This visualization is far more than static, not only can the data be rotated and shown from all angles.
Blender & Mastodon are linked together. You may use Blender to select objects, just as if it's a part of Mastodon.

https://user-images.githubusercontent.com/24407711/203746188-3193d841-30f0-4006-9e4f-df36087f353e.mov

(This is a plugin for the Mastodon cell tracking software used in biological research.
Please don't confuse it for the social network called Mastodon.)

## Installation

1. Install [Fiji](https://imagej.net/downloads) and [Blender](https://blender.org/download) on your computer. Make sure
   to install Blender as a "portable" installation. The plugin has been successfully tested with Blender 3.5, 3.6, 4.0,
   4.1 and 4.2. It is recommended to use the latest version of Blender. However, the plugin is not guaranteed to work
   with future versions of Blender. Showing spots as ellipsoids (see below) requires Blender 4.1 or newer.
2. Next step is to [activate](https://imagej.net/update-sites/following) the "Mastodon-Tomancak" update site in Fiji.
3. In Mastodon's main menu, you will find an entry ```Plugins > Setup Blender Addon ...```, click it and follow the instructions. 

That's it, the Mastodon Blender View is ready to be used. Simply click: ```Window > New Blender Window```.

#### Troubleshooting: Python packages installed in the wrong location

The installation routine installs a set of Python packages into Blender's bundled Python, located at
`<Blender installation folder>/Contents/Resources/5.*/python/lib/python3.1*/site-packages`.

On some systems with a pre-existing Python installation, these packages are instead installed into the user's local
site-packages directory at `<user home directory>/.local/lib/python3.1*/site-packages`. When this happens, Blender
cannot find the packages and the installation does not succeed.

If you run into this, you can fix it manually by copying the following folders and files from
`<user home directory>/.local/lib/python3.1*/site-packages` to
`<Blender installation folder>/Contents/Resources/5.*/python/lib/python3.1*/site-packages`:

* `bidict`
* `bidict-*.dist-info`
* `dateutil`
* `google`
* `grpc`
* `grpc_tools`
* `grpcio_tools-*.dist-info`
* `grpcio-*.dist-info`
* `pandas`
* `pandas-*.dist-info`
* `protobuf-*.dist-info`
* `python_dateutil-*.dist-info`
* `six-*.dist-info`
* `six.py`

## Usage

#### Quick Start

In the Mastodon main menu click ```Window > New Blender Window ...``` wait for 20 seconds, for the data to load in Blender. And play around! Finally make sure to find the "Mastodon 3D View" panel in Blender, it's useful. 

#### "Mastodon 3D View" panel in Blender

<img src="https://user-images.githubusercontent.com/24407711/203944663-f3b81845-ae51-4528-aa59-3fa5fb5aeef6.png" align="left" width="200px"/>

Click on the 3D view in Blender.
Press ```N```, This makes a few tabs appear on the right edge of the 3D view.
One of the tabs is called "Mastodon 3D View".
Click it and you will be able to:

* Select a Mastodon synchronization group
* Change sphere sizes
* Select a "tag set" (The colors will be visualized in the 3d view.)
* Update the "tag set" (If you made changes in tags in Mastodon.)

<br clear="left"/>

#### Synchronize Mastodon and Blender

In the Mastodon TrackScheme window click one of the lock symbols 1, 2 or 3.
In Blender go to the "Mastodon 3D View" panel, and under "Synchronization Group" choose the same number 1, 2 or 3.

![image](https://user-images.githubusercontent.com/24407711/203946393-b0ac8a2e-5457-4051-b0fe-8644c6d5ad65.png)
![image](https://user-images.githubusercontent.com/24407711/203945908-b26ace3f-21b4-407e-a204-a14bb5ac04ca.png)

Now the active time points and the active spot are synchronized between Blender and Mastodon.

#### Advanced Visuals: spots as ellipsoids

`Window > Blender Views > New Blender View (Advanced Visuals)` and `Export CSV for Blender` export the shape of the
spots (their covariance matrix, CSV columns `cxx, cxy, cxz, cyy, cyz, czz`). With Blender 4.1 or newer, the spots are
then shown as oriented ellipsoids instead of spheres. CSV files without these columns, older Blender versions and the
"Linked to Mastodon" view still show spheres.

![Spots shown as bounding spheres (left) and as Mastodon ellipsoids (right)](doc/ellipsoids.png)

To switch between ellipsoids and spheres in Blender:

1. Select the object `mesh`, either in the Outliner (top right) or by clicking the spots in the 3D viewport.
2. In the Properties Editor (bottom right), open the Modifier Properties (blue wrench icon).
3. Expand the modifier `geometry nodes modifier`. The checkbox `Show ellipsoids` is its last input. It is checked by
   default; uncheck it to show spheres.

| `Show ellipsoids` checked | `Show ellipsoids` unchecked |
|:---:|:---:|
| <img src="doc/blender_show_ellipsoids_on.png" width="400px" alt="Show ellipsoids checked"/> | <img src="doc/blender_show_ellipsoids_off.png" width="400px" alt="Show ellipsoids unchecked"/> |

## Project Details

#### Tutorials

* [Visualizing Cell Trajectories from Mastodon in Blender](https://artsnscience.eu/mastodon-blender-cell-trajectories/) —
  a step-by-step tutorial by Samuel Pantze on turning Mastodon's exported tracking data into polished, artistic
  3D renders using Blender's Geometry Nodes and Shader Nodes.

#### Status

The project is currently under development and at a prototype stage.
That said, the plugin can already be easily installed and used.

I'm open to suggestions on how to improve the tool.

#### Known Limitations

* The plugin assumes that the tracking data doesn't change.
  Changing the tracking data while using the 3D view, might lead to some unexpected behaviour.
* Tag sets are not automatically updated. You need to click ```Update Tags``` in
  Blender "Mastodon 3D View" tab.

#### License

The source code of this project is published under BSD 2 license.

#### Development

Maven is used as a build tool. It is therefore possible to open the project with Eclipse, IntelliJ or any other java IDE. The class `StartMastodonLauncher` may be used as an entry point to execute the code.

The project can be fully compiled with just one command:

```shell
mvn package
```

Once compiled, it can be launched with this command:

```
mvn -Dexec.mainClass=org.mastodon.blender.StartMastodonLauncher -Dexec.classpathScope=test clean test-compile exec:java
```

The Mastodon Blender View is an open source project.
You are welcome to contact me, if you would like to contribute.

#### How does it work?

Mastodon Blender View consists of two components.
An add-on for Blender that is written in Python and a plugin for Mastodon.
Both components communicate using google RPC library.
