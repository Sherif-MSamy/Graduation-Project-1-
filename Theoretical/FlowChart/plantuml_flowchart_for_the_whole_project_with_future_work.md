```plantuml
@startuml
actor User
participant Camera
participant Microphone
participant "ASR Model" as ASR
participant "SLR Model" as SLR
participant Display
participant TTS
participant Speaker

User -> Device: Power On
Device -> Hardware: Initialize
Device -> Software: Load Modules

loop While device is on
    User -> Device: Input

    alt Audio Detected
        User -> Microphone: Speak
        Microphone -> ASR: Audio
        ASR -> Device: Text
        Device -> Display: Show Text

    else Gesture Detected
        User -> Camera: Perform Sign
        Camera -> SLR: Video
        SLR -> Device: Text (for TTS only)
        Device -> TTS: Convert Text to Speech
        TTS -> Speaker: Speech Output

    end
end
@enduml
```