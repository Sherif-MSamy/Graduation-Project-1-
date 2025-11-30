Sub CreateProjectGanttChart()
    Dim ws As Worksheet
    Dim chartObj As ChartObject
    Dim ser As Series
    Dim lastRow As Long
    Dim startDate As Date
    Dim i As Integer
    
    ' --- CONFIGURATION ---
    ' Based on "September 2024" start mentioned in the project book
    startDate = DateSerial(2024, 9, 1)
    
    ' Create a new worksheet
    On Error Resume Next
    Set ws = ThisWorkbook.Worksheets("Project Gantt")
    If Not ws Is Nothing Then
        Application.DisplayAlerts = False
        ws.Delete
        Application.DisplayAlerts = True
    End If
    On Error GoTo 0
    
    Set ws = ThisWorkbook.Worksheets.Add
    ws.Name = "Project Gantt"
    
    ' --- DATA ENTRY ---
    ' Headers
    ws.Cells(1, 1).Value = "Phase"
    ws.Cells(1, 2).Value = "Task Description"
    ws.Cells(1, 3).Value = "Start Week"
    ws.Cells(1, 4).Value = "Duration (Weeks)"
    ws.Cells(1, 5).Value = "Start Date"
    ws.Cells(1, 6).Value = "End Date"
    ws.Cells(1, 7).Value = "Duration (Days)" ' Helper for chart
    
    ' Data from Graduation_Project_Book.tex
    ' Phase 1
    ws.Cells(2, 1).Value = "Phase 1: Research"
    ws.Cells(2, 2).Value = "Literature review, Component selection, Architectural design"
    ws.Cells(2, 3).Value = 1
    ws.Cells(2, 4).Value = 6
    
    ' Phase 2
    ws.Cells(3, 1).Value = "Phase 2: AI Development"
    ws.Cells(3, 2).Value = "Dataset curation, Whisper fine-tuning, Streaming wrapper"
    ws.Cells(3, 3).Value = 7
    ws.Cells(3, 4).Value = 8
    
    ' Phase 3
    ws.Cells(4, 1).Value = "Phase 3: Hardware"
    ws.Cells(4, 2).Value = "PCB design, 3D modeling, Embedded system setup"
    ws.Cells(4, 3).Value = 7
    ws.Cells(4, 4).Value = 10
    
    ' Phase 4
    ws.Cells(5, 1).Value = "Phase 4: Integration"
    ws.Cells(5, 2).Value = "Porting models, Optimization, Mobile app dev"
    ws.Cells(5, 3).Value = 15
    ws.Cells(5, 4).Value = 7
    
    ' Phase 5
    ws.Cells(6, 1).Value = "Phase 5: Testing"
    ws.Cells(6, 2).Value = "Field trials, Latency measurement, User feedback, Reporting"
    ws.Cells(6, 3).Value = 22
    ws.Cells(6, 4).Value = 7
    
    ' --- FORMULAS & FORMATTING ---
    lastRow = 6
    
    ' Calculate Dates
    For i = 2 To lastRow
        ' Start Date = Project Start + (Start Week - 1) * 7
        ws.Cells(i, 5).Value = startDate + (ws.Cells(i, 3).Value - 1) * 7
        ' End Date = Start Date + (Duration Weeks * 7)
        ws.Cells(i, 6).Value = ws.Cells(i, 5).Value + (ws.Cells(i, 4).Value * 7)
        ' Duration Days (for Chart)
        ws.Cells(i, 7).Value = ws.Cells(i, 4).Value * 7
    Next i
    
    ' Format Date Columns
    ws.Range("E2:F" & lastRow).NumberFormat = "mm/dd/yyyy"
    
    ' AutoFit Columns
    ws.Columns("A:G").AutoFit
    
    ' --- CHART CREATION ---
    ' Create Stacked Bar Chart
    Set chartObj = ws.ChartObjects.Add(Left:=350, Top:=20, Width:=600, Height:=300)
    
    With chartObj.Chart
        .ChartType = xlBarStacked
        .HasTitle = True
        .ChartTitle.Text = "Deaf-Mute Assistance Device Project Schedule"
        
        ' Remove default series
        Do Until .SeriesCollection.Count = 0
            .SeriesCollection(1).Delete
        Loop
        
        ' Add "Start Date" Series (Invisible spacer)
        Set ser = .SeriesCollection.NewSeries
        ser.Name = "Start Date"
        ser.Values = ws.Range("E2:E" & lastRow)
        ser.XValues = ws.Range("A2:A" & lastRow)
        
        ' Add "Duration" Series (Visible bars)
        Set ser = .SeriesCollection.NewSeries
        ser.Name = "Duration"
        ser.Values = ws.Range("G2:G" & lastRow)
        
        ' Format "Start Date" series to be invisible
        .SeriesCollection(1).Format.Fill.Visible = msoFalse
        .SeriesCollection(1).Format.Line.Visible = msoFalse
        
        ' Set Axis Scales
        .Axes(xlValue).MinimumScale = CDbl(startDate)
        .Axes(xlValue).MaximumScale = CDbl(ws.Cells(lastRow, 6).Value) + 10
        .Axes(xlValue).TickLabels.NumberFormat = "mm/dd"
        
        ' Reverse Category Order (so Phase 1 is at top)
        .Axes(xlCategory).ReversePlotOrder = True
        .Axes(xlCategory).TickLabelPosition = xlTickLabelPositionLow
    End With
    
    MsgBox "Gantt Chart generated based on project book data!", vbInformation
End Sub
