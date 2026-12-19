# Discern demo

Research use only. Use the bundled recorded examples throughout the demo.

- Start on the **landing page**: read the three calls and the roles, then press **Log in** and sign in (the sidebar appears after login and shows only what that role may use).
- Open **Check a sample**, download the example CSV, select it in the file picker, and choose **Open result**. Compare the catalogue call, lab finding, and saved model score. Open the sample details to find the study method.
- Choose a **Send for lab test** example. Open **Pooled archive summary** to show the recorded carrier count and its interval. Explain the difference between the model score and the call.
- Move the prevalence slider to a lower value and update the estimates. The PPV moves with the assumed prevalence while the archived prediction stays fixed.
- Open **Review queue**, select the unresolved view, and inspect the order. Download the roster and import a subset of IDs to create a smaller view.
- Open **Study results**, select the catalogue and model experiments, then open the evaluation context report for the uncertainty intervals. Show the preregistered ship decision and the model card.

Language, sound and phone screen (about one minute): choose **తెలుగు** or **हिन्दी** in the top bar and open a result. Show the icon, colour and word for the call, and press **Play sound** (the buzzer differs for each call; Telugu speech needs a Telugu voice on the computer, so say so if none is installed). Narrow the browser window to phone width and show that nothing scrolls sideways. Press **Guide** to replay the five-step introduction. Say that the Telugu and Hindi text is a draft that still needs a native-speaker review, and that the study pages stay in English. Details and measurements: [I18N.md](I18N.md).

Reproduce the saved acceptance checks with `make verify`. Read [the result registry](RESULTS.md) for sources and [the decision log](DECISIONS.md) for the rationale.

For the jury presentation, including the verified demo upload file `demo/jury_demo.csv`, see [JURY_SCRIPT.md](JURY_SCRIPT.md).
