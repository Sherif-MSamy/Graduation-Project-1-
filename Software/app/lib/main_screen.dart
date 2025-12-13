import 'package:app/home_connected_screen.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_svg/flutter_svg.dart';

class MainScreen extends StatelessWidget {
  const MainScreen({super.key});

  @override
  Widget build(BuildContext context) {
    SystemChrome.setSystemUIOverlayStyle(
      SystemUiOverlayStyle.light.copyWith(
        statusBarColor: Colors.transparent,
        statusBarIconBrightness: Brightness.dark,
      ),
    );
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
            child: Column(
              children: [
                const SizedBox(
                  height: 40,
                ), // Added top spacing since bar is gone
                // --- User Guide Button ---
                _buildGlassmorphicButton(
                  height: 250,
                  onTap: null,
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
                        'User Guide',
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

                // --- Connect Button ---
                _buildGlassmorphicButton(
                  height: 100,
                  onTap: () {
                    Navigator.push(
                      context,
                      MaterialPageRoute(
                        builder: (context) => const HomeConnectedScreen(),
                      ),
                    );
                  },
                  child: const Text(
                    'Connect',
                    style: TextStyle(
                      fontFamily: 'Inria Sans',
                      fontWeight: FontWeight.bold,
                      fontSize: 32,
                      color: Color(0xFF424242),
                    ),
                  ),
                ),

                const SizedBox(
                  height: 20,
                ), // Spacing between Connect and Settings
                // --- Settings Button ---
                _buildGlassmorphicButton(
                  height: 100,
                  onTap: () {
                    // TODO: Implement settings functionality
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
              ],
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildGlassmorphicButton({
    required double height,
    VoidCallback? onTap,
    required Widget child,
  }) {
    return GestureDetector(
      onTap: onTap,
      child: Container(
        height: height,
        width: double.infinity,
        decoration: BoxDecoration(
          color: const Color.fromRGBO(255, 255, 255, 0.4),
          borderRadius: BorderRadius.circular(20),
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
