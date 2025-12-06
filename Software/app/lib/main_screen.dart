import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_svg/flutter_svg.dart';

class MainScreen extends StatelessWidget {
  const MainScreen({super.key});

  @override
  Widget build(BuildContext context) {
    SystemChrome.setSystemUIOverlayStyle(SystemUiOverlayStyle.light.copyWith(
      statusBarColor: Colors.transparent,
      statusBarIconBrightness: Brightness.dark,
    ));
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
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    const SizedBox(width: 24),
                    SvgPicture.asset(
                      'assets/status_bar_icon.svg',
                      height: 13.937,
                    ),
                    GestureDetector(
                      onTap: () {
                        // TODO: Implement settings functionality
                      },
                      child: SvgPicture.asset(
                        'assets/settings_icon.svg',
                        width: 24,
                        height: 24,
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 20),
                _buildGlassmorphicButton(
                  height: 250,
                  onTap: () {
                    // TODO: Implement User Guide functionality
                  },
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
                _buildGlassmorphicButton(
                  height: 100,
                  onTap: () {
                    // TODO: Implement connect functionality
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
              ],
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildGlassmorphicButton(
      {required double height, required VoidCallback onTap, required Widget child}) {
    return GestureDetector(
      onTap: onTap,
      child: Container(
        height: height,
        width: double.infinity,
        decoration: BoxDecoration(
          color: const Color.fromRGBO(255, 255, 255, 0.4),
          borderRadius: BorderRadius.circular(20),
          boxShadow: [
            BoxShadow(
              color: const Color.fromRGBO(255, 255, 255, 0.3),
              spreadRadius: 1,
              blurRadius: 1,
              offset: const Offset(1, 1),
            ),
            BoxShadow(
              color: const Color.fromRGBO(255, 255, 255, 0.2),
              spreadRadius: 1,
              blurRadius: 1,
              offset: const Offset(1, 1),
            ),
            BoxShadow(
              color: const Color.fromRGBO(255, 255, 255, 0.3),
              spreadRadius: 1,
              blurRadius: 1,
              offset: const Offset(-1, -1),
            ),
            BoxShadow(
              color: const Color.fromRGBO(255, 255, 255, 0.2),
              spreadRadius: 1,
              blurRadius: 1,
              offset: const Offset(-1, -1),
            ),
          ],
        ),
        child: Center(child: child),
      ),
    );
  }
}


