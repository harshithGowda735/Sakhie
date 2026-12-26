package com.sakhie.mother.ui.screens

import android.Manifest
import android.content.pm.PackageManager
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.core.content.ContextCompat
import com.journeyapps.barcodescanner.ScanContract
import com.journeyapps.barcodescanner.ScanOptions
import com.sakhie.mother.core.FamilyStrings
import com.sakhie.mother.data.local.PreferencesStore
import com.sakhie.mother.data.model.ConsentPermissions
import com.sakhie.mother.data.model.PairedFamilyRelationship
import com.sakhie.mother.data.model.SupportedLanguage
import com.sakhie.mother.data.model.ValidatedInvitation
import com.sakhie.mother.data.remote.PairingApiClient
import com.sakhie.mother.ui.theme.DeepEspresso
import com.sakhie.mother.ui.theme.Terracotta
import com.sakhie.mother.ui.theme.WarmMuted
import com.sakhie.mother.ui.theme.WarmSurface
import kotlinx.coroutines.launch

@Composable
fun FamilyConnectionScreen(
    language: SupportedLanguage,
    preferencesStore: PreferencesStore
) {
    val strings = FamilyStrings.forLanguage(language)
    val context = LocalContext.current
    val scope = rememberCoroutineScope()

    val pairingClient = remember {
        PairingApiClient(
            baseUrlProvider = { preferencesStore.backendBaseUrl },
            accessTokenProvider = { preferencesStore.accessToken }
        )
    }

    var isSignedIn by remember { mutableStateOf(preferencesStore.accessToken.isNotBlank()) }
    var showEmailSignIn by remember { mutableStateOf(false) }
    var showManualCodeEntry by remember { mutableStateOf(false) }
    var motherName by remember { mutableStateOf("Amma") }
    var authName by remember { mutableStateOf("") }
    var authEmail by remember { mutableStateOf("") }
    var authPassword by remember { mutableStateOf("") }
    var isRegisterMode by remember { mutableStateOf(false) }

    var manualCode by remember { mutableStateOf("") }
    var pendingToken by remember { mutableStateOf<String?>(null) }
    var validatedInvite by remember { mutableStateOf<ValidatedInvitation?>(null) }
    var pendingConsents by remember { mutableStateOf(ConsentPermissions()) }

    var relationships by remember { mutableStateOf<List<PairedFamilyRelationship>>(emptyList()) }
    var busy by remember { mutableStateOf(false) }
    var statusMessage by remember { mutableStateOf<String?>(null) }
    var errorMessage by remember { mutableStateOf<String?>(null) }

    fun loadRelationships() {
        if (!isSignedIn) return
        scope.launch {
            try {
                relationships = pairingClient.listRelationships()
            } catch (e: Exception) {
                errorMessage = e.message
            }
        }
    }

    fun validateToken(raw: String) {
        if (raw.isBlank()) return
        busy = true
        errorMessage = null
        statusMessage = null
        scope.launch {
            try {
                val res = if (isSignedIn) {
                    pairingClient.validateInvitation(raw)
                } else {
                    pairingClient.previewInvitationPublic(raw)
                }
                pendingToken = raw.trim()
                validatedInvite = res
                pendingConsents = ConsentPermissions()
            } catch (e: Exception) {
                errorMessage = e.message
            } finally {
                busy = false
            }
        }
    }

    val qrLauncher = rememberLauncherForActivityResult(ScanContract()) { result ->
        val scanned = result.contents
        if (!scanned.isNullOrBlank()) {
            manualCode = scanned
            validateToken(scanned)
        }
    }

    val launchScanner = {
        val opts = ScanOptions()
            .setDesiredBarcodeFormats(ScanOptions.QR_CODE)
            .setPrompt(strings.scanQrButton)
            .setBeepEnabled(false)
            .setOrientationLocked(true)
        qrLauncher.launch(opts)
    }

    val cameraPermissionLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { granted ->
        if (granted) {
            launchScanner()
        } else {
            errorMessage = strings.cameraDenied
        }
    }

    LaunchedEffect(isSignedIn) {
        if (isSignedIn) loadRelationships()
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .verticalScroll(rememberScrollState())
            .padding(20.dp),
        verticalArrangement = Arrangement.spacedBy(16.dp)
    ) {
        Text(
            text = strings.title,
            fontSize = 26.sp,
            fontWeight = FontWeight.Bold,
            color = DeepEspresso
        )
        Text(
            text = strings.subtitle,
            fontSize = 16.sp,
            color = WarmMuted
        )

        errorMessage?.let {
            Text(it, color = Color(0xFFA63A3A), fontSize = 15.sp, fontWeight = FontWeight.SemiBold)
        }
        statusMessage?.let {
            Text(it, color = Color(0xFF3E6B4F), fontSize = 15.sp, fontWeight = FontWeight.SemiBold)
        }

        if (!isSignedIn && validatedInvite == null && !showEmailSignIn) {
            val welcomeHeadline = when (language.code) {
                "kn-IN" -> "ನಮಸ್ಕಾರ! ನಿಮ್ಮ ಕುಟುಂಬದೊಂದಿಗೆ ಸಂಪರ್ಕಿಸೋಣ."
                "hi-IN" -> "नमस्ते! आइए आपको आपके परिवार से जोड़ें।"
                else -> "Hello! Let's connect you with your family."
            }
            val enterCodeLabel = when (language.code) {
                "kn-IN" -> "ಕನೆಕ್ಷನ್ ಕೋಡ್ ನಮೂದಿಸಿ"
                "hi-IN" -> "कनेक्शन कोड दर्ज करें"
                else -> "Enter Connection Code"
            }
            val alreadyAccountLabel = when (language.code) {
                "kn-IN" -> "ಈಗಾಗಲೇ ಖಾತೆ ಇದೆಯೇ? ಸೈನ್ ಇನ್ ಮಾಡಿ"
                "hi-IN" -> "पहले से खाता है? साइन इन करें"
                else -> "Already have an account? Sign in"
            }

            Card(
                colors = CardDefaults.cardColors(containerColor = WarmSurface),
                shape = RoundedCornerShape(22.dp),
                modifier = Modifier.fillMaxWidth()
            ) {
                Column(
                    modifier = Modifier.padding(22.dp),
                    verticalArrangement = Arrangement.spacedBy(16.dp),
                    horizontalAlignment = Alignment.CenterHorizontally
                ) {
                    Text(
                        text = "SAKHIE",
                        fontSize = 30.sp,
                        fontWeight = FontWeight.Bold,
                        color = Terracotta
                    )
                    Text(
                        text = welcomeHeadline,
                        fontSize = 20.sp,
                        fontWeight = FontWeight.SemiBold,
                        color = DeepEspresso
                    )
                    Button(
                        enabled = !busy,
                        onClick = {
                            val hasCamera = ContextCompat.checkSelfPermission(
                                context, Manifest.permission.CAMERA
                            ) == PackageManager.PERMISSION_GRANTED
                            if (hasCamera) launchScanner() else cameraPermissionLauncher.launch(Manifest.permission.CAMERA)
                        },
                        colors = ButtonDefaults.buttonColors(containerColor = Terracotta),
                        modifier = Modifier.fillMaxWidth().height(64.dp)
                    ) {
                        Text(strings.scanQrButton, fontSize = 19.sp, fontWeight = FontWeight.Bold)
                    }

                    OutlinedButton(
                        enabled = !busy,
                        onClick = { showManualCodeEntry = !showManualCodeEntry },
                        modifier = Modifier.fillMaxWidth().height(58.dp)
                    ) {
                        Text(enterCodeLabel, fontSize = 18.sp, fontWeight = FontWeight.SemiBold)
                    }

                    if (showManualCodeEntry) {
                        OutlinedTextField(
                            value = manualCode,
                            onValueChange = { manualCode = it },
                            label = { Text(strings.manualCodeHint) },
                            modifier = Modifier.fillMaxWidth()
                        )
                        Button(
                            enabled = !busy && manualCode.isNotBlank(),
                            onClick = { validateToken(manualCode) },
                            colors = ButtonDefaults.buttonColors(containerColor = Color(0xFF4A6E59)),
                            modifier = Modifier.fillMaxWidth().height(56.dp)
                        ) {
                            Text(strings.checkInviteButton, fontSize = 18.sp, fontWeight = FontWeight.Bold)
                        }
                    }

                    OutlinedButton(
                        onClick = { showEmailSignIn = true },
                        modifier = Modifier.fillMaxWidth()
                    ) {
                        Text(alreadyAccountLabel, fontSize = 15.sp, color = WarmMuted)
                    }
                }
            }
            return@Column
        }

        if (!isSignedIn && showEmailSignIn && validatedInvite == null) {
            Card(
                colors = CardDefaults.cardColors(containerColor = WarmSurface),
                shape = RoundedCornerShape(18.dp),
                modifier = Modifier.fillMaxWidth()
            ) {
                Column(modifier = Modifier.padding(18.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                    Text(strings.signInTitle, fontSize = 20.sp, fontWeight = FontWeight.SemiBold, color = DeepEspresso)
                    Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                        OutlinedButton(
                            onClick = { isRegisterMode = false },
                            modifier = Modifier.weight(1f)
                        ) { Text(strings.signIn) }
                        OutlinedButton(
                            onClick = { isRegisterMode = true },
                            modifier = Modifier.weight(1f)
                        ) { Text(strings.createAccount) }
                    }
                    if (isRegisterMode) {
                        OutlinedTextField(
                            value = authName,
                            onValueChange = { authName = it },
                            label = { Text(strings.nameLabel) },
                            modifier = Modifier.fillMaxWidth()
                        )
                    }
                    OutlinedTextField(
                        value = authEmail,
                        onValueChange = { authEmail = it },
                        label = { Text(strings.emailLabel) },
                        modifier = Modifier.fillMaxWidth()
                    )
                    OutlinedTextField(
                        value = authPassword,
                        onValueChange = { authPassword = it },
                        label = { Text(strings.passwordLabel) },
                        visualTransformation = PasswordVisualTransformation(),
                        modifier = Modifier.fillMaxWidth()
                    )
                    Button(
                        enabled = !busy,
                        onClick = {
                            busy = true
                            errorMessage = null
                            scope.launch {
                                try {
                                    val tokens = if (isRegisterMode) {
                                        pairingClient.registerMother(
                                            authName, authEmail, authPassword, language.code
                                        )
                                    } else {
                                        pairingClient.login(authEmail, authPassword)
                                    }
                                    preferencesStore.accessToken = tokens.accessToken
                                    preferencesStore.refreshToken = tokens.refreshToken
                                    preferencesStore.authUserName = tokens.userName
                                    isSignedIn = true
                                } catch (e: Exception) {
                                    errorMessage = e.message
                                } finally {
                                    busy = false
                                }
                            }
                        },
                        colors = ButtonDefaults.buttonColors(containerColor = Terracotta),
                        modifier = Modifier.fillMaxWidth().height(54.dp)
                    ) {
                        Text(
                            if (isRegisterMode) strings.createAccount else strings.signIn,
                            fontSize = 18.sp,
                            fontWeight = FontWeight.Bold
                        )
                    }
                    OutlinedButton(
                        onClick = { showEmailSignIn = false },
                        modifier = Modifier.fillMaxWidth()
                    ) {
                        Text(strings.scanQrButton, fontSize = 15.sp)
                    }
                }
            }
            return@Column
        }

        // Invitation scan & manual fallback
        if (validatedInvite == null) {
            Card(
                colors = CardDefaults.cardColors(containerColor = WarmSurface),
                shape = RoundedCornerShape(18.dp),
                modifier = Modifier.fillMaxWidth()
            ) {
                Column(modifier = Modifier.padding(18.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                    Button(
                        enabled = !busy,
                        onClick = {
                            val hasCamera = ContextCompat.checkSelfPermission(
                                context, Manifest.permission.CAMERA
                            ) == PackageManager.PERMISSION_GRANTED
                            if (hasCamera) launchScanner() else cameraPermissionLauncher.launch(Manifest.permission.CAMERA)
                        },
                        colors = ButtonDefaults.buttonColors(containerColor = Terracotta),
                        modifier = Modifier.fillMaxWidth().height(58.dp)
                    ) {
                        Text(strings.scanQrButton, fontSize = 18.sp, fontWeight = FontWeight.Bold)
                    }

                    OutlinedTextField(
                        value = manualCode,
                        onValueChange = { manualCode = it },
                        label = { Text(strings.manualCodeHint) },
                        modifier = Modifier.fillMaxWidth()
                    )
                    OutlinedButton(
                        enabled = !busy && manualCode.isNotBlank(),
                        onClick = { validateToken(manualCode) },
                        modifier = Modifier.fillMaxWidth().height(52.dp)
                    ) {
                        Text(strings.checkInviteButton, fontSize = 16.sp)
                    }
                }
            }
        } else {
            val invite = validatedInvite!!
            val token = pendingToken.orEmpty()
            Card(
                colors = CardDefaults.cardColors(containerColor = WarmSurface),
                shape = RoundedCornerShape(18.dp),
                modifier = Modifier.fillMaxWidth()
            ) {
                Column(modifier = Modifier.padding(18.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
                    Text(
                        "${strings.inviteFromTitle} ${invite.inviterName}",
                        fontSize = 22.sp,
                        fontWeight = FontWeight.Bold,
                        color = DeepEspresso
                    )
                    Text(strings.consentExplanation, fontSize = 15.sp, color = WarmMuted)

                    ConsentSwitchRow(
                        label = strings.permTranscripts,
                        checked = pendingConsents.shareConversationTranscripts
                    ) { pendingConsents = pendingConsents.copy(shareConversationTranscripts = it) }

                    ConsentSwitchRow(
                        label = strings.permActivity,
                        checked = pendingConsents.shareActivityHistory
                    ) { pendingConsents = pendingConsents.copy(shareActivityHistory = it) }

                    ConsentSwitchRow(
                        label = strings.permVoiceStatus,
                        checked = pendingConsents.shareVoiceMessageStatus
                    ) { pendingConsents = pendingConsents.copy(shareVoiceMessageStatus = it) }

                    ConsentSwitchRow(
                        label = strings.permPayments,
                        checked = pendingConsents.sharePaymentRequests
                    ) { pendingConsents = pendingConsents.copy(sharePaymentRequests = it) }

                    Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                        Button(
                            enabled = !busy,
                            onClick = {
                                busy = true
                                scope.launch {
                                    try {
                                        if (isSignedIn) {
                                            pairingClient.respondToInvitation(token, "accept", pendingConsents)
                                        } else {
                                            val tokens = pairingClient.onboardWithInvitation(
                                                tokenOrPayload = token,
                                                motherName = motherName,
                                                languageCode = language.code,
                                                permissions = pendingConsents
                                            )
                                            preferencesStore.accessToken = tokens.accessToken
                                            preferencesStore.refreshToken = tokens.refreshToken
                                            preferencesStore.authUserName = tokens.userName
                                            isSignedIn = true
                                        }
                                        validatedInvite = null
                                        pendingToken = null
                                        manualCode = ""
                                        statusMessage = strings.savedNotice
                                        loadRelationships()
                                    } catch (e: Exception) {
                                        errorMessage = e.message
                                    } finally {
                                        busy = false
                                    }
                                }
                            },
                            colors = ButtonDefaults.buttonColors(containerColor = Color(0xFF4A6E59)),
                            modifier = Modifier.weight(1f).height(56.dp)
                        ) { Text(strings.acceptButton, fontSize = 17.sp, fontWeight = FontWeight.Bold) }

                        OutlinedButton(
                            enabled = !busy,
                            onClick = {
                                busy = true
                                scope.launch {
                                    try {
                                        pairingClient.respondToInvitation(token, "reject", pendingConsents)
                                        validatedInvite = null
                                        pendingToken = null
                                        manualCode = ""
                                    } catch (e: Exception) {
                                        errorMessage = e.message
                                    } finally {
                                        busy = false
                                    }
                                }
                            },
                            modifier = Modifier.weight(1f).height(56.dp)
                        ) { Text(strings.rejectButton, fontSize = 17.sp) }
                    }
                }
            }
        }

        // Connected family relationships & live privacy controls
        relationships.forEach { rel ->
            var localConsents by remember(rel.id, rel.consents) { mutableStateOf(rel.consents) }
            Card(
                colors = CardDefaults.cardColors(containerColor = WarmSurface),
                shape = RoundedCornerShape(18.dp),
                modifier = Modifier.fillMaxWidth()
            ) {
                Column(modifier = Modifier.padding(18.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    Text(
                        "${strings.connectedWith} ${rel.caregiverName}",
                        fontSize = 20.sp,
                        fontWeight = FontWeight.Bold,
                        color = DeepEspresso
                    )
                    if (rel.status == "revoked") {
                        Text(strings.disconnectedLabel, color = Color(0xFFA63A3A), fontSize = 16.sp)
                    } else {
                        Text(strings.privacyTitle, fontSize = 15.sp, color = WarmMuted)
                        ConsentSwitchRow(strings.permTranscripts, localConsents.shareConversationTranscripts) { next ->
                            val updated = localConsents.copy(shareConversationTranscripts = next)
                            localConsents = updated
                            scope.launch {
                                try {
                                    pairingClient.updateConsent(rel.id, updated)
                                    statusMessage = strings.savedNotice
                                } catch (e: Exception) { errorMessage = e.message }
                            }
                        }
                        ConsentSwitchRow(strings.permActivity, localConsents.shareActivityHistory) { next ->
                            val updated = localConsents.copy(shareActivityHistory = next)
                            localConsents = updated
                            scope.launch {
                                try {
                                    pairingClient.updateConsent(rel.id, updated)
                                    statusMessage = strings.savedNotice
                                } catch (e: Exception) { errorMessage = e.message }
                            }
                        }
                        ConsentSwitchRow(strings.permVoiceStatus, localConsents.shareVoiceMessageStatus) { next ->
                            val updated = localConsents.copy(shareVoiceMessageStatus = next)
                            localConsents = updated
                            scope.launch {
                                try {
                                    pairingClient.updateConsent(rel.id, updated)
                                    statusMessage = strings.savedNotice
                                } catch (e: Exception) { errorMessage = e.message }
                            }
                        }
                        ConsentSwitchRow(strings.permPayments, localConsents.sharePaymentRequests) { next ->
                            val updated = localConsents.copy(sharePaymentRequests = next)
                            localConsents = updated
                            scope.launch {
                                try {
                                    pairingClient.updateConsent(rel.id, updated)
                                    statusMessage = strings.savedNotice
                                } catch (e: Exception) { errorMessage = e.message }
                            }
                        }
                        Spacer(modifier = Modifier.height(6.dp))
                        Button(
                            onClick = {
                                scope.launch {
                                    try {
                                        pairingClient.revokeRelationship(rel.id)
                                        loadRelationships()
                                    } catch (e: Exception) { errorMessage = e.message }
                                }
                            },
                            colors = ButtonDefaults.buttonColors(containerColor = Color(0xFFA63A3A)),
                            modifier = Modifier.fillMaxWidth().height(52.dp)
                        ) {
                            Text(strings.disconnectButton, fontSize = 16.sp, fontWeight = FontWeight.Bold)
                        }
                    }
                }
            }
        }

        OutlinedButton(
            onClick = {
                preferencesStore.clearAuth()
                isSignedIn = false
                relationships = emptyList()
                validatedInvite = null
            },
            modifier = Modifier.fillMaxWidth().height(50.dp)
        ) {
            Text(strings.signOut, fontSize = 16.sp)
        }
    }
}

@Composable
private fun ConsentSwitchRow(
    label: String,
    checked: Boolean,
    onCheckedChange: (Boolean) -> Unit
) {
    Row(
        modifier = Modifier.fillMaxWidth(),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.SpaceBetween
    ) {
        Text(
            text = label,
            fontSize = 16.sp,
            color = DeepEspresso,
            modifier = Modifier.weight(1f).padding(end = 12.dp)
        )
        Switch(checked = checked, onCheckedChange = onCheckedChange)
    }
}
