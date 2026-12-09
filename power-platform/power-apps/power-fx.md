# Power Fx Starter Library

Use generated display/logical names selected from IntelliSense. Choice syntax can differ by environment.

## Save Draft

```powerfx
SubmitForm(frmDataset)
```

## Submit after form success

Set `varSubmitAfterSave` when the Submit button is chosen. In `frmDataset.OnSuccess`:

```powerfx
If(
    varSubmitAfterSave,
    Patch(
        'DQI Datasets',
        frmDataset.LastSubmit,
        {
            Status: 'Dataset Status'.Submitted,
            'Submitted On': Now()
        }
    );
    Notify("Dataset submitted for validation.", NotificationType.Success);
    Set(varSubmitAfterSave, false);
    Navigate(scrDatasetDetail)
)
```

Do not Patch `frmDataset.LastSubmit` before the form has successfully created the row/file.

## Protect non-Draft inputs

```powerfx
If(
    varDataset.Status = 'Dataset Status'.Draft,
    DisplayMode.Edit,
    DisplayMode.View
)
```

## Validate file conceptually

The File control property depends on the generated form card. Use its actual uploaded filename property:

```powerfx
!IsBlank(<uploaded-file-name>) &&
EndsWith(Lower(<uploaded-file-name>), ".csv")
```

## Delegable issue list

```powerfx
SortByColumns(
    Filter(
        'DQI Issues',
        IsBlank(txtIssueSearch.Text) || StartsWith(Title, txtIssueSearch.Text),
        IsBlank(cmbStatus.Selected) || Status = cmbStatus.Selected.Value,
        IsBlank(cmbSeverity.Selected) || Severity = cmbSeverity.Selected.Value
    ),
    "createdon",
    SortOrder.Descending
)
```

Watch the formula bar for delegation warnings and test realistic record volumes.

## Resolve with required evidence

```powerfx
If(
    IsBlank(Trim(txtResolutionComment.Text)),
    Notify("Enter a resolution comment.", NotificationType.Error),
    Patch(
        'DQI Issues',
        varIssue,
        {
            Status: 'Issue Status'.Resolved,
            'Resolution Comment': Trim(txtResolutionComment.Text),
            'Resolved On': Now()
        }
    )
)
```

## Overdue text

```powerfx
If(
    varIssue.Status <> 'Issue Status'.Closed &&
    varIssue.'Due Date' < Today(),
    "Overdue",
    "On track"
)
```

## Accessibility

- Every icon-only button: meaningful `AccessibleLabel`.
- Status: icon/text as well as color.
- Error text: plain-language message next to the field.
- Use logical `TabIndex`; test keyboard-only flow at 200% zoom.

## Security warning

`Visible` and `DisplayMode` are user experience controls, not authorization. Dataverse roles must deny unauthorized updates even when a user calls the table outside the canvas app.
