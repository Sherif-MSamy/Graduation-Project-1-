import 'package:flutter/material.dart';
import 'package:app/transcript_screen.dart';
import 'package:flutter_svg/flutter_svg.dart';

// Enum to define which mode is currently active
enum ControlMode { brightness, fontSize }

class HomeConnectedScreen extends StatefulWidget {
  const HomeConnectedScreen({super.key});

  @override
  State<HomeConnectedScreen> createState() => _HomeConnectedScreenState();
}

class _HomeConnectedScreenState extends State<HomeConnectedScreen> {
  // State variables
  ControlMode _currentMode = ControlMode.brightness; // Default is brightness
  double _brightnessValue = 60;
  double _fontSizeValue = 18; // Default font size

  // Colors
  final Color _activeColor = const Color(0xFF2E66F5);
  final Color _inactiveColor = const Color(0xFF9D9D9D);

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: Container(
          width: double.infinity,
          height: double.infinity,
          decoration: const BoxDecoration(
            gradient: LinearGradient(
              colors: [Color(0xFFD4C2EA), Color(0xFFD6E8A1)],
              begin: Alignment.topLeft,
              end: Alignment.bottomRight,
            ),
          ),
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 30.0),
            child: SingleChildScrollView(
              // Added SingleChildScrollView to prevent overflow on smaller screens
              // since we added more buttons vertically.
              child: Column(
                children: [
                  // --- Spacing (Top Bar Removed) ---
                  const SizedBox(height: 40),

                  // --- Main Title Button ---
                  _buildGlassmorphicButton(
                    height: 250,
                    onTap: () {},
                    child: Row(
                      mainAxisAlignment: MainAxisAlignment.center,
                      children: [
                        SvgPicture.asset(
                          'assets/user_guide_icon.svg',
                          width: 48,
                          height: 48,
                        ),
                        const SizedBox(width: 10),
                        const Text(
                          'Home Connected',
                          style: TextStyle(
                            fontFamily: 'Inria Sans',
                            fontWeight: FontWeight.bold,
                            fontSize: 32,
                            color: Color(0xFF424242),
                          ),
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(height: 20),

                  // --- Toggle Buttons (Brightness / Font Size) ---
                  LayoutBuilder(
                    builder: (context, constraints) {
                      return Row(
                        mainAxisAlignment: MainAxisAlignment.spaceBetween,
                        children: [
                          // Brightness Button
                          _buildSmallGlassmorphicButton(
                            width: (constraints.maxWidth / 2) - 15,
                            isActive: _currentMode == ControlMode.brightness,
                            onTap: () {
                              setState(() {
                                _currentMode = ControlMode.brightness;
                              });
                            },
                            child: Column(
                              mainAxisAlignment: MainAxisAlignment.center,
                              children: [
                                SvgPicture.asset(
                                  'assets/brightness_icon.svg',
                                  width: 72,
                                  height: 72,
                                  colorFilter: ColorFilter.mode(
                                    _currentMode == ControlMode.brightness
                                        ? _activeColor
                                        : _inactiveColor,
                                    BlendMode.srcIn,
                                  ),
                                ),
                                const SizedBox(height: 10),
                                Text(
                                  'Brightness',
                                  style: TextStyle(
                                    fontFamily: 'Inria Sans',
                                    fontWeight: FontWeight.bold,
                                    fontSize: 14,
                                    color:
                                        _currentMode == ControlMode.brightness
                                        ? _activeColor
                                        : _inactiveColor,
                                  ),
                                ),
                              ],
                            ),
                          ),

                          // Font Size Button
                          _buildSmallGlassmorphicButton(
                            width: (constraints.maxWidth / 2) - 15,
                            isActive: _currentMode == ControlMode.fontSize,
                            onTap: () {
                              setState(() {
                                _currentMode = ControlMode.fontSize;
                              });
                            },
                            child: Column(
                              mainAxisAlignment: MainAxisAlignment.center,
                              children: [
                                SvgPicture.asset(
                                  'assets/font_icon.svg',
                                  width: 72,
                                  height: 72,
                                  colorFilter: ColorFilter.mode(
                                    _currentMode == ControlMode.fontSize
                                        ? _activeColor
                                        : _inactiveColor,
                                    BlendMode.srcIn,
                                  ),
                                ),
                                const SizedBox(height: 10),
                                Text(
                                  'Font Size',
                                  style: TextStyle(
                                    fontFamily: 'Inria Sans',
                                    fontWeight: FontWeight.bold,
                                    fontSize: 14,
                                    color: _currentMode == ControlMode.fontSize
                                        ? _activeColor
                                        : _inactiveColor,
                                  ),
                                ),
                              ],
                            ),
                          ),
                        ],
                      );
                    },
                  ),
                  const SizedBox(height: 20),

                  // --- Slider Section ---
                  _buildGlassmorphicContainer(
                    height: 80,
                    child: Padding(
                      padding: const EdgeInsets.symmetric(horizontal: 20.0),
                      child: Row(
                        children: [
                          // Dynamic Icon based on selection
                          SvgPicture.asset(
                            _currentMode == ControlMode.brightness
                                ? 'assets/brightness_icon.svg'
                                : 'assets/font_icon.svg',
                            width: 30,
                            height: 30,
                            colorFilter: const ColorFilter.mode(
                              Color(0xFF424242),
                              BlendMode.srcIn,
                            ),
                          ),
                          Expanded(
                            child: Slider(
                              value: _currentMode == ControlMode.brightness
                                  ? _brightnessValue
                                  : _fontSizeValue,
                              min: _currentMode == ControlMode.brightness
                                  ? 0
                                  : 12,
                              max: _currentMode == ControlMode.brightness
                                  ? 100
                                  : 40,
                              onChanged: (value) {
                                setState(() {
                                  if (_currentMode == ControlMode.brightness) {
                                    _brightnessValue = value;
                                  } else {
                                    _fontSizeValue = value;
                                  }
                                });
                              },
                              activeColor: _activeColor,
                              inactiveColor: Colors.white,
                            ),
                          ),
                          Text(
                            (_currentMode == ControlMode.brightness
                                    ? _brightnessValue
                                    : _fontSizeValue)
                                .toInt()
                                .toString(),
                            style: const TextStyle(
                              fontFamily: 'Inria Sans',
                              fontWeight: FontWeight.bold,
                              fontSize: 14,
                              color: Color(0xFF424242),
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
                  const SizedBox(height: 20),

                  // --- Show Transcript Button ---
                  _buildGlassmorphicButton(
                    height: 100,
                    onTap: () {
                      Navigator.push(
                        context,
                        MaterialPageRoute(
                          builder: (context) => const TranscriptScreen(),
                        ),
                      );
                    },
                    child: const Text(
                      'Show Transcript',
                      style: TextStyle(
                        fontFamily: 'Inria Sans',
                        fontWeight: FontWeight.bold,
                        fontSize: 32,
                        color: Color(0xFF424242),
                      ),
                    ),
                  ),

                  const SizedBox(height: 20),

                  // --- Settings Button (Added) ---
                  _buildGlassmorphicButton(
                    height: 100,
                    onTap: () {
                      // TODO: Implement settings logic
                    },
                    child: Row(
                      mainAxisAlignment: MainAxisAlignment.center,
                      children: [
                        SvgPicture.asset(
                          'assets/settings_icon.svg',
                          width: 35,
                          height: 35,
                          colorFilter: const ColorFilter.mode(
                            Color(0xFF424242),
                            BlendMode.srcIn,
                          ),
                        ),
                        const SizedBox(width: 10),
                        const Text(
                          'Settings',
                          style: TextStyle(
                            fontFamily: 'Inria Sans',
                            fontWeight: FontWeight.bold,
                            fontSize: 32,
                            color: Color(0xFF424242),
                          ),
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(height: 30), // Bottom padding
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }

  // Helper widgets

  Widget _buildGlassmorphicContainer({
    required double height,
    required Widget child,
    Color? borderColor,
  }) {
    return Container(
      height: height,
      width: double.infinity,
      decoration: BoxDecoration(
        color: const Color.fromRGBO(255, 255, 255, 0.4),
        borderRadius: BorderRadius.circular(20),
        border: borderColor != null
            ? Border.all(color: borderColor, width: 2)
            : null,
        boxShadow: const [
          BoxShadow(
            color: Color.fromRGBO(255, 255, 255, 0.3),
            spreadRadius: 1,
            blurRadius: 1,
            offset: Offset(1, 1),
          ),
          BoxShadow(
            color: Color.fromRGBO(255, 255, 255, 0.2),
            spreadRadius: 1,
            blurRadius: 1,
            offset: Offset(1, 1),
          ),
          BoxShadow(
            color: Color.fromRGBO(255, 255, 255, 0.3),
            spreadRadius: 1,
            blurRadius: 1,
            offset: Offset(-1, -1),
          ),
          BoxShadow(
            color: Color.fromRGBO(255, 255, 255, 0.2),
            spreadRadius: 1,
            blurRadius: 1,
            offset: Offset(-1, -1),
          ),
        ],
      ),
      child: Center(child: child),
    );
  }

  Widget _buildGlassmorphicButton({
    required double height,
    required VoidCallback onTap,
    required Widget child,
  }) {
    return GestureDetector(
      onTap: onTap,
      child: _buildGlassmorphicContainer(height: height, child: child),
    );
  }

  Widget _buildSmallGlassmorphicButton({
    required double width,
    required VoidCallback onTap,
    required Widget child,
    bool isActive = false,
  }) {
    return GestureDetector(
      onTap: onTap,
      child: Container(
        height: 200,
        width: width,
        decoration: BoxDecoration(
          color: const Color.fromRGBO(255, 255, 255, 0.4),
          borderRadius: BorderRadius.circular(20),
          border: isActive
              ? Border.all(color: const Color(0xFF2E66F5), width: 2)
              : null,
          boxShadow: const [
            BoxShadow(
              color: Color.fromRGBO(255, 255, 255, 0.3),
              spreadRadius: 1,
              blurRadius: 1,
              offset: Offset(1, 1),
            ),
            BoxShadow(
              color: Color.fromRGBO(255, 255, 255, 0.2),
              spreadRadius: 1,
              blurRadius: 1,
              offset: Offset(1, 1),
            ),
            BoxShadow(
              color: Color.fromRGBO(255, 255, 255, 0.3),
              spreadRadius: 1,
              blurRadius: 1,
              offset: Offset(-1, -1),
            ),
            BoxShadow(
              color: Color.fromRGBO(255, 255, 255, 0.2),
              spreadRadius: 1,
              blurRadius: 1,
              offset: Offset(-1, -1),
            ),
          ],
        ),
        child: Center(child: child),
      ),
    );
  }
}
