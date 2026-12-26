# B2R N3F confirmation

The two Markdown reports are also included in the archive. The public scores include file names, identifiers and locations. The archive excludes model weights, vector caches and training logs.

Reassemble the parts in this directory and compare the digest with archive_sha256 in manifest.json.

~~~bash
cat confirm.zip.[0-9][0-9][0-9] > confirm.zip
sha256sum confirm.zip
unzip -t confirm.zip
unzip confirm.zip
~~~
