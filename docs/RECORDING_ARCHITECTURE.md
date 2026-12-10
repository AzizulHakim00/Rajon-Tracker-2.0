# Recording architecture

The user selects a Windows display and confirms capture for the current session. The app enumerates physical display rectangles, then starts FFmpeg with explicit offset and size arguments. The recorder uses 15 fps, an output capped at 1920 by 1080, H.264, YUV420p, a fast-start MP4 and no audio. The GUI receives state transitions from QProcess. A Windows Job Object owns the encoder's lifetime.

Startup requires a reported frame. Recording monitors progress, display topology, file size and free space. Stop sends FFmpeg its graceful quit command. The process writes a unique staging file, and a second subprocess decodes the first frame before publication. A failed attempt is discarded. Synthetic tests separately decode complete outputs.

The Windows wheel supplied FFmpeg 7.1 essentials from Gyan with GPL and libx264 enabled. Full native capture correctness and corresponding-source/redistribution obligations remain release gates. Windows interprets crop coordinates through the capture process, so the device checklist includes distinct test content on monitors with mixed DPI and negative offsets. [FFmpeg 7.1 capture implementation](https://ffmpeg.org/doxygen/7.1/gdigrab_8c_source.html)
