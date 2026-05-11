```plantuml
@startuml
title Mode 1: Speech-to-Text Flow for Deaf-Mute Assistance Device

start

:Power On Device / Enter Speech-to-Text Mode;

partition Initialization {
    :Initialize Hardware
    (Microphone, Display);
    :Load Software Module
    (ASR);
}

:Ready for Audio Input;

repeat
    :Capture Audio via Microphone Array;
    note right
        - Noise Reduction
        - Direction of Arrival Estimation
    end note
    :Process Audio with ASR Model
    (e.g., Whisper, Wav2Vec 2.0);
    :Generate Text from Speech;
    :Display Transcription on Screen;
repeat while (Continue Speech-to-Text?) is (yes)

stop

@enduml
```