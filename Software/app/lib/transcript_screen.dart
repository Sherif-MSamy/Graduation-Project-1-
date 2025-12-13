import 'package:flutter/material.dart';
import 'dart:ui'; // For BackdropFilter

class TranscriptScreen extends StatelessWidget {
  const TranscriptScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      extendBodyBehindAppBar: true, // Allow body to extend behind the app bar
      appBar: AppBar(
        backgroundColor: Colors.transparent, // Make app bar transparent
        elevation: 0, // Remove shadow
        title: Row(
          mainAxisAlignment: MainAxisAlignment.end,
          children: [
            Icon(Icons.settings, color: Color(0xFF424242)), // Settings icon
          ],
        ),
      ),
      body: Stack(
        children: [
          // Background with blur effect if needed (e.g., for the glassmorphic effect)
          // You might need a more complex setup for the full glassmorphic background
          // as seen in the Figma design, which has a gradient-like blur.
          Container(
            decoration: BoxDecoration(
              gradient: LinearGradient(
                begin: Alignment.topLeft,
                end: Alignment.bottomRight,
                colors: [
                  Color(0xFFE0E0FF), // Light purple
                  Color(0xFFE6FFF2), // Light green
                ],
              ),
            ),
          ),
          SafeArea(
            child: Column(
              children: [
                Expanded(
                  child: ListView(
                    padding: const EdgeInsets.all(10.0),
                    children: [
                      _buildTranscriptBubble(
                        context,
                        'hello my name is Ahmed',
                        isUser: true,
                      ),
                      _buildTranscriptBubble(
                        context,
                        'Lorem ipsum dolor sit amet consectetur. Consequat varius vel laoreet phasellus sit congue et aliquam in. Vitae lorem quam augue arcu augue sit. Cursus sed augue nullam etiam amet molestie adipiscing. Eget amet venenatis in tincidunt viverra non donec nullam cum. Cras sollicitudin facilisis arcu quis faucibus urna nullam. Pulvinar risus nunc eget pretium. Tincidunt.',
                        isUser: false,
                      ),
                      _buildTranscriptBubble(
                        context,
                        'Lorem ipsum dolor sit amet consectetur. Consequat varius vel laoreet phasellus sit congue et aliquam in. Vitae lorem quam augue arcu augue sit. Cursus sed augue nullam etiam amet molestie adipiscing.',
                        isUser: true,
                      ),
                      _buildTranscriptBubble(
                        context,
                        'Lorem ipsum dolor sit amet consectetur. Consequat varius vel laoreet phasellus sit congue et aliquam in. Vitae lorem quam augue arcu augue sit. Cursus sed augue nullam etiam amet molestie adipiscing. Eget amet venenatis in tincidunt viverra non donec nullam cum. Cras sollicitudin facilisis arcu quis faucibus urna nullam. Pulvinar risus nunc eget pretium. Tincidunt.',
                        isUser: false,
                      ),
                    ],
                  ),
                ),
                _buildBottomInputBar(context),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildTranscriptBubble(
    BuildContext context,
    String text, {
    required bool isUser,
  }) {
    return Align(
      alignment: isUser ? Alignment.centerLeft : Alignment.centerRight,
      child: Container(
        margin: const EdgeInsets.symmetric(vertical: 5.0, horizontal: 8.0),
        padding: const EdgeInsets.all(10.0),
        decoration: BoxDecoration(
          color: Color.fromARGB(
            (255 * 0.4).round(),
            255,
            255,
            255,
          ), // Glassmorphic background
          borderRadius: BorderRadius.circular(10.0),
          boxShadow: [
            BoxShadow(
              color: Color.fromARGB((255 * 0.6).round(), 255, 255, 255),
              offset: Offset(1, 1),
              blurRadius: 4,
              spreadRadius: 0,
            ),
            BoxShadow(
              color: Color.fromARGB((255 * 0.4).round(), 255, 255, 255),
              offset: Offset(1, 1),
              blurRadius: 4,
              spreadRadius: 0,
            ),
            BoxShadow(
              color: Color.fromARGB((255 * 0.6).round(), 255, 255, 255),
              offset: Offset(-1, -1),
              blurRadius: 4,
              spreadRadius: 0,
            ),
            BoxShadow(
              color: Color.fromARGB((255 * 0.4).round(), 255, 255, 255),
              offset: Offset(-1, -1),
              blurRadius: 4,
              spreadRadius: 0,
            ),
          ],
        ),
        child: ClipRRect(
          borderRadius: BorderRadius.circular(10.0),
          child: BackdropFilter(
            filter: ImageFilter.blur(sigmaX: 3.5, sigmaY: 3.5),
            child: Padding(
              padding: const EdgeInsets.all(8.0),
              child: Row(
                mainAxisSize: MainAxisSize.min,
                crossAxisAlignment: CrossAxisAlignment.end,
                children: [
                  Flexible(
                    child: Text(
                      text,
                      style: TextStyle(
                        fontFamily: 'Inria Sans',
                        fontSize: 15,
                        fontWeight: FontWeight.bold,
                        color: Color(0xFF424242),
                      ),
                    ),
                  ),
                  const SizedBox(width: 8),
                  Icon(Icons.mic, size: 20, color: Color(0xFF424242)),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildBottomInputBar(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10.0, vertical: 0.0),
      height: 80,
      decoration: BoxDecoration(
        color: Color.fromARGB((255 * 0.4).round(), 255, 255, 255),
        borderRadius: BorderRadius.only(
          topLeft: Radius.circular(20.0),
          topRight: Radius.circular(20.0),
          bottomLeft: Radius.circular(30.0),
          bottomRight: Radius.circular(30.0),
        ),
        boxShadow: [
          BoxShadow(
            color: Color.fromARGB((255 * 0.6).round(), 255, 255, 255),
            offset: Offset(1, 1),
            blurRadius: 4,
            spreadRadius: 0,
          ),
          BoxShadow(
            color: Color.fromARGB((255 * 0.4).round(), 255, 255, 255),
            offset: Offset(1, 1),
            blurRadius: 4,
            spreadRadius: 0,
          ),
          BoxShadow(
            color: Color.fromARGB((255 * 0.6).round(), 255, 255, 255),
            offset: Offset(-1, -1),
            blurRadius: 4,
            spreadRadius: 0,
          ),
          BoxShadow(
            color: Color.fromARGB((255 * 0.4).round(), 255, 255, 255),
            offset: Offset(-1, -1),
            blurRadius: 4,
            spreadRadius: 0,
          ),
        ],
      ),
      child: ClipRRect(
        borderRadius: BorderRadius.only(
          topLeft: Radius.circular(20.0),
          topRight: Radius.circular(20.0),
          bottomLeft: Radius.circular(30.0),
          bottomRight: Radius.circular(30.0),
        ),
        child: BackdropFilter(
          filter: ImageFilter.blur(sigmaX: 3.5, sigmaY: 3.5),
          child: Row(
            mainAxisAlignment: MainAxisAlignment.spaceAround,
            children: [
              // Keyboard Icon
              Container(
                width: 40,
                height: 40,
                decoration: BoxDecoration(
                  color: Color.fromARGB((255 * 0.4).round(), 255, 255, 255),
                  borderRadius: BorderRadius.circular(10.0),
                  boxShadow: [
                    BoxShadow(
                      color: Color.fromARGB((255 * 0.6).round(), 255, 255, 255),
                      offset: Offset(1, 1),
                      blurRadius: 4,
                      spreadRadius: 0,
                    ),
                    BoxShadow(
                      color: Color.fromARGB((255 * 0.4).round(), 255, 255, 255),
                      offset: Offset(1, 1),
                      blurRadius: 4,
                      spreadRadius: 0,
                    ),
                    BoxShadow(
                      color: Color.fromARGB((255 * 0.6).round(), 255, 255, 255),
                      offset: Offset(-1, -1),
                      blurRadius: 4,
                      spreadRadius: 0,
                    ),
                    BoxShadow(
                      color: Color.fromARGB((255 * 0.4).round(), 255, 255, 255),
                      offset: Offset(-1, -1),
                      blurRadius: 4,
                      spreadRadius: 0,
                    ),
                  ],
                ),
                child: ClipRRect(
                  borderRadius: BorderRadius.circular(10.0),
                  child: BackdropFilter(
                    filter: ImageFilter.blur(sigmaX: 3.5, sigmaY: 3.5),
                    child: Icon(
                      Icons.keyboard,
                      color: Color(0xFF424242),
                      size: 24,
                    ),
                  ),
                ),
              ),
              // Waveform/Audio Input Indicator
              Expanded(
                child: Container(
                  margin: const EdgeInsets.symmetric(horizontal: 10.0),
                  height: 40,
                  decoration: BoxDecoration(
                    color: Color.fromARGB((255 * 0.4).round(), 255, 255, 255),
                    borderRadius: BorderRadius.circular(10.0),
                    boxShadow: [
                      BoxShadow(
                        color: Color.fromARGB(
                          (255 * 0.6).round(),
                          255,
                          255,
                          255,
                        ),
                        offset: Offset(1, 1),
                        blurRadius: 4,
                        spreadRadius: 0,
                      ),
                      BoxShadow(
                        color: Color.fromARGB(
                          (255 * 0.4).round(),
                          255,
                          255,
                          255,
                        ),
                        offset: Offset(1, 1),
                        blurRadius: 4,
                        spreadRadius: 0,
                      ),
                      BoxShadow(
                        color: Color.fromARGB(
                          (255 * 0.6).round(),
                          255,
                          255,
                          255,
                        ),
                        offset: Offset(-1, -1),
                        blurRadius: 4,
                        spreadRadius: 0,
                      ),
                      BoxShadow(
                        color: Color.fromARGB(
                          (255 * 0.4).round(),
                          255,
                          255,
                          255,
                        ),
                        offset: Offset(-1, -1),
                        blurRadius: 4,
                        spreadRadius: 0,
                      ),
                    ],
                  ),
                  child: ClipRRect(
                    borderRadius: BorderRadius.circular(10.0),
                    child: BackdropFilter(
                      filter: ImageFilter.blur(sigmaX: 3.5, sigmaY: 3.5),
                      child: Center(child: _WaveformWidget()),
                    ),
                  ),
                ),
              ),
              // Stop Button
              Container(
                width: 40,
                height: 40,
                decoration: BoxDecoration(
                  color: Color.fromARGB((255 * 0.4).round(), 255, 255, 255),
                  borderRadius: BorderRadius.circular(10.0),
                  boxShadow: [
                    BoxShadow(
                      color: Color.fromARGB((255 * 0.6).round(), 255, 255, 255),
                      offset: Offset(1, 1),
                      blurRadius: 4,
                      spreadRadius: 0,
                    ),
                    BoxShadow(
                      color: Color.fromARGB((255 * 0.4).round(), 255, 255, 255),
                      offset: Offset(1, 1),
                      blurRadius: 4,
                      spreadRadius: 0,
                    ),
                    BoxShadow(
                      color: Color.fromARGB((255 * 0.6).round(), 255, 255, 255),
                      offset: Offset(-1, -1),
                      blurRadius: 4,
                      spreadRadius: 0,
                    ),
                    BoxShadow(
                      color: Color.fromARGB((255 * 0.4).round(), 255, 255, 255),
                      offset: Offset(-1, -1),
                      blurRadius: 4,
                      spreadRadius: 0,
                    ),
                  ],
                ),
                child: ClipRRect(
                  borderRadius: BorderRadius.circular(10.0),
                  child: BackdropFilter(
                    filter: ImageFilter.blur(sigmaX: 3.5, sigmaY: 3.5),
                    child: Icon(Icons.stop, color: Color(0xFF424242), size: 24),
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _WaveformWidget extends StatelessWidget {
  const _WaveformWidget(); // Removed super.key

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      width: 109.999, // Based on Figma design, approximate total width
      height: 33.201, // Based on Figma design, approximate total height
      child: Stack(
        children: [
          _buildWaveformBar(left: 6.34, top: 9.99, height: 13.515),
          _buildWaveformBar(left: 3.17, top: 12.34, height: 8.814),
          _buildWaveformBar(left: 0, top: 14.69, height: 4.113),
          _buildWaveformBar(left: 44.36, top: 4.11, height: 25.268),
          _buildWaveformBar(left: 25.35, top: 12.05, height: 9.402),
          _buildWaveformBar(left: 63.37, top: 9.99, height: 13.222),
          _buildWaveformBar(left: 91.89, top: 13.22, height: 6.758),
          _buildWaveformBar(left: 9.51, top: 10.58, height: 12.046),
          _buildWaveformBar(left: 47.53, top: 5.58, height: 22.036),
          _buildWaveformBar(left: 28.52, top: 10.58, height: 12.046),
          _buildWaveformBar(left: 66.54, top: 12.05, height: 9.402),
          _buildWaveformBar(left: 95.06, top: 8.52, height: 16.16),
          _buildWaveformBar(left: 12.67, top: 8.23, height: 16.747),
          _buildWaveformBar(left: 50.7, top: 4.11, height: 25.268),
          _buildWaveformBar(left: 31.69, top: 13.52, height: 6.464),
          _buildWaveformBar(left: 69.71, top: 14.69, height: 3.82),
          _buildWaveformBar(left: 98.23, top: 9.4, height: 14.397),
          _buildWaveformBar(left: 15.84, top: 4.41, height: 24.68),
          _buildWaveformBar(left: 53.87, top: 6.76, height: 19.979),
          _buildWaveformBar(left: 82.39, top: 7.05, height: 19.392),
          _buildWaveformBar(left: 34.86, top: 0, height: 33.201),
          _buildWaveformBar(left: 72.88, top: 12.63, height: 8.227),
          _buildWaveformBar(left: 101.4, top: 13.22, height: 6.758),
          _buildWaveformBar(left: 19.01, top: 8.52, height: 16.454),
          _buildWaveformBar(left: 57.04, top: 10.87, height: 11.459),
          _buildWaveformBar(left: 85.56, top: 7.05, height: 19.392),
          _buildWaveformBar(left: 38.02, top: 4.99, height: 23.505),
          _buildWaveformBar(left: 76.05, top: 4.99, height: 23.505),
          _buildWaveformBar(left: 104.57, top: 11.16, height: 11.165),
          _buildWaveformBar(left: 22.18, top: 12.63, height: 7.933),
          _buildWaveformBar(left: 60.21, top: 6.46, height: 20.273),
          _buildWaveformBar(left: 88.72, top: 4.11, height: 24.974),
          _buildWaveformBar(left: 41.19, top: 6.46, height: 20.273),
          _buildWaveformBar(left: 79.22, top: 10.58, height: 12.046),
          _buildWaveformBar(left: 107.74, top: 14.69, height: 4.113),
        ],
      ),
    );
  }

  Widget _buildWaveformBar({
    required double left,
    required double top,
    required double height,
  }) {
    return Positioned(
      left: left,
      top: top,
      width: 2.263, // Constant width from Figma
      height: height,
      child: Container(
        decoration: BoxDecoration(
          color: Color(0xFF2e66f5), // Blue color from Figma
          borderRadius: BorderRadius.circular(
            34.195,
          ), // Rounded corners from Figma
        ),
      ),
    );
  }
}
