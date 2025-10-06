## 6- A Systematic Review of Commercial Smart Gloves - Current Status and Applications

### Summary

This comprehensive systematic review examines the current landscape of commercial smart gloves, analyzing their technological capabilities and applications over the past 40 years of development. Despite extensive research efforts and technological advances, smart gloves have not yet achieved mainstream adoption. However, recent years have witnessed the emergence of improved devices with enhanced features, increasingly used for research purposes. The paper systematically reviews 24 commercial smart gloves following PRISMA guidelines for systematic reviews covering the period 2015-2021. The study focuses on three primary capabilities: (i) hand and finger pose estimation and motion tracking, (ii) kinesthetic feedback, and (iii) tactile feedback. The research proposes a detailed reference model for hand and finger movements (degrees of freedom) to facilitate comparison between different devices. The authors identified 24 commercial smart gloves that met the inclusion criteria: currently active, commercial, fully portable smart gloves providing some of the three main capabilities for the entire hand. The review encompasses technologies involved, main applications, and current development status, highlighting the need for standardized frameworks to support end users and researchers in comparing and selecting appropriate devices.

### Research Context and Background

- **Development Timeline**: 40 years of smart glove development for human-computer interaction
- **Market Status**: Despite advances, mainstream adoption has not yet occurred
- **Recent Developments**: Improved devices with enhanced features increasingly used for research
- **Research Gap**: Need for systematic comparison and evaluation frameworks
- **Target**: Full hand commercial smart gloves with practical applications

### Systematic Review Methodology

#### PRISMA Guidelines Implementation:
- **Database Search**: Primary searches conducted in MDPI, Elsevier, Springer, Taylor and Francis, and IEEE Xplore
- **Secondary Source**: Google Scholar utilized for additional findings
- **Search Terms**: Comprehensive keywords including "cyber glove", "data glove", "force-feedback glove", "glove-based system", "haptic glove", "sensory glove", "smart glove", "virtual glove", and "VR glove"
- **Time Period**: Limited to 2015-2021 with English language publications only
- **Screening Process**: Two-stage screening including title/abstract and full-text evaluation

#### Inclusion/Exclusion Criteria:
- **Inclusion**: Active commercial wearable devices designed for the full hand
- **Exclusion**: Non-commercial devices, discontinued products, non-wearable systems, restricted hand movement devices, partial hand devices, and devices lacking proper smart glove capabilities

#### Systematic Process:
- **Initial Dataset**: Large dataset of candidate devices
- **Final Selection**: 24 commercial smart gloves meeting all criteria
- **Discard Reason**: Many devices excluded for not meeting inclusion criteria

### Human Hand Model and Degrees of Freedom (DoF)

#### Anatomical Reference Model:
- **Total DoF**: 23 degrees of freedom in the human hand
- **Finger DoF**: Four in each of the four fingers (excluding thumb)
- **Thumb DoF**: Six degrees of freedom
- **Wrist DoF**: Three degrees of freedom

#### Detailed Movement Classification:
- **Regular Fingers (excluding thumb)**:
  - PIP (Proximal Interphalangeal) and DIP (Distal Interphalangeal) joints: Extension/Flexion (E/F)
  - MCP (Metacarpophalangeal) joint: Extension/Flexion (E/F) and Adduction/Abduction (A/A)
- **Thumb**:
  - IP (Interphalangeal) and MCP joints: Extension/Flexion (E/F)
  - TM (Thumb Metacarpal) joint: Extension/Flexion (E/F) and Adduction/Abduction (A/A)
- **Wrist**:
  - Extension/Flexion (pitch)
  - Adduction/Abduction (yaw) 
  - Pronation/Supination (roll)

### Primary Capabilities Analysis

#### 1. Hand and Finger Pose Estimation and Motion Tracking:
- **Core Function**: Real-time capture and analysis of hand and finger movements
- **Technologies Employed**:
  - **IMU (Inertial Measurement Units)**: Measure acceleration, rotational speed, and orientation using 3-axis accelerometer, gyroscope, and magnetometer
  - **Bend (Flex) Sensors**: Piezo resistive elements that change resistance when bent
  - **Strain (Stretch) Sensors**: Provide changing signals based on stretching
  - **Rotational Sensors**: Convert angular position to electrical signals
  - **Hybrid Approaches**: Combining different technologies to address individual limitations

#### 2. Kinesthetic Feedback:
- **Passive Actuation (Impedance Control)**: Resistance applied based on movement patterns
- **Active Actuation (Admittance Control)**: Force applied to physically move fingers
- **Technologies**:
  - Servo motors for precise actuation
  - Magnetic friction brakes for resistance
  - Pneumatic systems for force application

#### 3. Tactile Feedback:
- **Primary Technology**: Vibration-based feedback
- **Common Implementation**: Linear Resonant Actuators (LRAs)
- **Location**: Positioned on fingertips, thumb, and palm areas
- **Function**: Simulating touch and texture sensations

### Glove Design Categories

#### 1. Exoskeleton Gloves:
- **Structure**: Framework located on the back of the hand with strings/links attached to fingers
- **Mechanism**: External mechanical structure supporting finger movements
- **Applications**: High-precision force feedback applications

#### 2. Fabric Gloves:
- **Coverage**: Full hand and finger coverage with sensors/actuators integrated inside
- **Material**: Flexible textile-based construction
- **Comfort**: Enhanced wearing comfort for extended use
- **Integration**: Seamless integration of electronic components

#### 3. Strip Gloves:
- **Coverage**: Partial coverage at specific sensor/actuator locations
- **Design**: Targeted placement of technology at critical points
- **Weight Reduction**: Minimized overall glove weight
- **Flexibility**: Maintains natural hand movement

#### 4. Open Fingertip Gloves:
- **Design**: Fingertips remain uncovered
- **Functionality**: Maintains tactile sensitivity of fingertips
- **Applications**: Tasks requiring fine tactile perception
- **Hybrid Approach**: Combining coverage with direct tactile access

### Technical Specifications and Features

#### Ergonomic Properties:
- **Weight Range**: Varies from 50 to 300 grams depending on design and features
- **Battery Life**: Autonomy between 2 to 10 hours based on usage and technology
- **Connectivity**: Wireless options including Bluetooth and Wi-Fi
- **Adjustability**: Size adaptability for varying hand sizes

#### Performance Characteristics:
- **Sensor Accuracy**: Varies based on technology and calibration
- **Response Time**: Latency considerations for real-time applications
- **Durability**: Construction quality for extended use
- **Calibration Requirements**: Periodic adjustment needs

### Market Analysis and Pricing

- **Price Range**: Generally above €1000 for commercial devices
- **Market Positioning**: Premium segment, not accessible to general consumers
- **Value Proposition**: Specialized applications justify high pricing
- **Market Maturity**: Technology not yet mature for all application fields

### Application Areas and Use Cases

#### 1. Medicine & Remote Healthcare:
- **Surgical Training**: Precise hand movement simulation
- **Rehabilitation**: Patient recovery monitoring and assistance
- **Remote Consultations**: Telemedicine applications
- **Medical Simulation**: Training for complex procedures

#### 2. Motion Capture:
- **Entertainment Industry**: Animation and game development
- **Biomechanics Research**: Movement analysis studies
- **Sports Training**: Performance analysis and improvement
- **Virtual Production**: Real-time character animation

#### 3. Video Games:
- **Immersive Gaming**: Enhanced player interaction
- **VR/AR Applications**: Realistic hand interaction in virtual worlds
- **Accessibility**: Gaming for users with specific needs
- **Innovation**: New gameplay mechanics

#### 4. Simulation & Training:
- **Industrial Training**: Complex equipment operation
- **Emergency Response**: Crisis simulation scenarios
- **Military Applications**: Combat and tactical training
- **Professional Development**: Skill acquisition programs

#### 5. 3D Object Manipulation:
- **Design and Modeling**: Real-time 3D creation and modification
- **Engineering**: Virtual prototyping and testing
- **Art and Creativity**: Digital art creation tools
- **Scientific Visualization**: Complex data interaction

#### 6. XR Applications:
- **Virtual Reality**: Full hand presence in virtual environments
- **Augmented Reality**: Integration of digital and physical elements
- **Mixed Reality**: Advanced interaction capabilities
- **Extended Reality**: Comprehensive immersive experiences

### Key Findings and Market Insights

#### Technology Maturity:
- **Application-Specific Maturity**: Some applications (medicine, simulation, motion capture) show commercial viability
- **General Market**: Technology not yet mature enough for all fields
- **Research Focus**: Ongoing development and improvement required
- **Commercial Viability**: Proven in specialized domains

#### Market Status:
- **Growing Interest**: Significant ongoing investment and development
- **Active Initiatives**: Multiple companies actively developing solutions
- **Research Applications**: Increasing use in academic and research settings
- **Commercial Deployment**: Limited but expanding in specialized fields

#### Technical Challenges:
- **Standardization**: Lack of common standards and comparison frameworks
- **Comparison Difficulties**: Variety of options and features complicates selection
- **Technology Integration**: Combining multiple capabilities effectively
- **User Experience**: Balancing functionality with comfort

### Trends and Future Directions

#### Technology Trends:
- **Sensor Fusion**: Combining multiple technologies for enhanced capabilities
- **Portability**: Trend toward portable and autonomous devices
- **Wireless Connectivity**: Emphasis on wireless communication solutions
- **Miniaturization**: Reducing size and weight while improving functionality

#### Market Trends:
- **Specialized Applications**: Focus on specific high-value use cases
- **Research Adoption**: Increasing acceptance in research environments
- **Price Sensitivity**: Need for cost-effective solutions
- **Standardization Needs**: Growing demand for comparison frameworks

### Research Implications and Recommendations

#### Immediate Needs:
- **Standardization**: Development of comparison and evaluation frameworks
- **Open-Source Initiatives**: Community-driven development approaches
- **Reference Models**: Common standards for capability comparison
- **Performance Metrics**: Consistent evaluation criteria

#### Future Research Directions:
- **Technology Integration**: Combining multiple feedback modalities
- **User Experience**: Improving comfort and usability
- **Cost Reduction**: Developing more affordable solutions
- **Cross-Application Learning**: Adapting success from one domain to another

### Conclusion

This systematic review reveals that while significant interest exists in commercial smart gloves with numerous active development initiatives, the field still requires standardization and comparison frameworks to facilitate better market development and research applications. The 24 identified commercial smart gloves demonstrate diverse capabilities across hand tracking, kinesthetic feedback, and tactile feedback, but lack unified evaluation criteria. The study highlights the need for reference models to support end users and researchers in comparing and selecting appropriate devices. Despite the technology's 40-year development history and recent advances, smart gloves have yet to achieve mainstream adoption, though specialized applications in medicine, simulation, and motion capture show promising commercial viability. The review establishes a foundation for future development by providing detailed analysis of current capabilities and identifying key areas for advancement.

### Additional Technical Insights

#### Inertial Measurement Unit (IMU) Technology:
IMUs are critical components in many commercial smart gloves, providing comprehensive motion tracking through three types of sensors: accelerometers measure linear acceleration, gyroscopes measure angular velocity, and magnetometers provide orientation relative to the Earth's magnetic field. Advanced IMU systems combine these measurements using sensor fusion algorithms like Kalman filters to provide accurate and stable estimates of hand position and orientation. The accuracy of IMU-based tracking can be affected by magnetic interference, drift over time, and the need for frequent recalibration, making them most suitable for applications where absolute positioning is less critical than relative movement tracking.

#### Flex Sensor Technology and Calibration:
Flex sensors are resistive devices that change their electrical resistance based on the degree of bending. These sensors are typically made from materials like conductive polymers or carbon-based composites that exhibit piezoresistive properties. For accurate gesture recognition, flex sensors require careful calibration to account for manufacturing variations, hysteresis effects, and individual differences in finger flexibility. Advanced calibration procedures may include individual finger range-of-motion assessment and adaptive algorithms that adjust sensitivity based on user-specific characteristics.

#### Haptic Feedback Systems:
Kinesthetic feedback systems in commercial gloves employ various actuation technologies to provide force feedback. Servo motor-based systems offer precise control over force magnitude and direction but can be bulky and power-intensive. Magnetic friction brake systems provide variable resistance based on electrical current without generating active forces, making them suitable for passive haptic feedback. Pneumatic systems use compressed air to create forces but require external air supply or compressors. The selection of haptic technology involves trade-offs between force magnitude, power consumption, size, weight, and cost.

#### Sensor Fusion Techniques:
Modern commercial smart gloves often combine multiple sensor types to improve tracking accuracy and robustness. Sensor fusion algorithms combine data from IMUs, flex sensors, and other components using techniques like complementary filtering, Kalman filtering, or machine learning-based approaches. These algorithms can compensate for the limitations of individual sensor types—for example, using IMU data for dynamic movements while relying on flex sensors for static hand postures where IMU data becomes unreliable.

#### Ergonomic and Usability Considerations:
Commercial smart gloves must balance technical capabilities with user comfort for extended wear. Weight distribution is critical, as the human hand is sensitive to unbalanced loads that can cause fatigue. Power management is essential for wireless systems, with battery placement affecting both balance and weight. Materials must allow natural hand movement while securing sensors and electronics in place. The design must also consider hand size variations, with adjustable straps or sizing options to accommodate the population range.

#### Wireless Communication Protocols:
Modern commercial smart gloves utilize various wireless technologies to connect with computing systems without hindering hand movement. Bluetooth Low Energy (BLE) is commonly used for its low power consumption and widespread compatibility with consumer devices. Wi-Fi provides higher bandwidth for applications requiring high data throughput, such as real-time motion capture. Some systems use proprietary protocols optimized for low latency and high reliability in specific applications. The choice of wireless technology affects range, latency, power consumption, and compatibility with different computing platforms.


