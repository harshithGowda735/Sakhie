package com.sakhie.mother.ui.components

import android.content.Intent
import android.net.Uri
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.sakhie.mother.core.EmergencyStrings
import com.sakhie.mother.ui.theme.DeepEspresso
import com.sakhie.mother.ui.theme.SageGreen
import com.sakhie.mother.ui.theme.WarmBorder
import com.sakhie.mother.ui.theme.WarmMuted
import com.sakhie.mother.ui.theme.WarmSurface

data class TrustedContactUi(
    val id: String,
    val contactName: String,
    val relationshipLabel: String,
    val phoneNumber: String
)

@Composable
fun EmergencyAssistCard(
    strings: EmergencyStrings,
    contacts: List<TrustedContactUi>,
    activeStatus: String? = null,
    onRequestHelp: () -> Unit,
    onDialerOpened: (TrustedContactUi) -> Unit,
    onCancel: () -> Unit,
    modifier: Modifier = Modifier
) {
    val context = LocalContext.current
    val openDialer: (TrustedContactUi) -> Unit = { contact ->
        val dialIntent = Intent(Intent.ACTION_DIAL, Uri.parse("tel:${contact.phoneNumber}"))
        context.startActivity(dialIntent)
        onDialerOpened(contact)
    }

    val sonContact = contacts.firstOrNull {
        it.relationshipLabel.contains("son", ignoreCase = true) ||
            it.relationshipLabel.contains("beta", ignoreCase = true)
    } ?: contacts.firstOrNull()

    Card(
        modifier = modifier.fillMaxWidth(),
        shape = RoundedCornerShape(22.dp),
        colors = CardDefaults.cardColors(containerColor = WarmSurface),
        border = BorderStroke(1.5.dp, WarmBorder)
    ) {
        Column(
            modifier = Modifier.padding(18.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp)
        ) {
            Text(
                text = strings.title,
                fontSize = 18.sp,
                fontWeight = FontWeight.Bold,
                color = DeepEspresso
            )

            Text(
                text = strings.dialerNote,
                fontSize = 14.sp,
                color = WarmMuted
            )

            when (activeStatus) {
                "awaiting_confirmation" -> Text(
                    text = strings.statusAwaitingConfirmation,
                    fontSize = 15.sp,
                    fontWeight = FontWeight.SemiBold,
                    color = Color(0xFF8A5A00)
                )
                "contact_attempted" -> Text(
                    text = strings.statusContactAttempted,
                    fontSize = 15.sp,
                    fontWeight = FontWeight.SemiBold,
                    color = SageGreen
                )
                "cancelled" -> Text(
                    text = strings.statusCancelled,
                    fontSize = 15.sp,
                    color = WarmMuted
                )
            }

            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(10.dp)
            ) {
                Button(
                    onClick = onRequestHelp,
                    colors = ButtonDefaults.buttonColors(containerColor = Color(0xFFB3261E)),
                    modifier = Modifier
                        .weight(1f)
                        .height(60.dp)
                        .semantics { contentDescription = strings.helpButton }
                ) {
                    Text(
                        text = strings.helpButton,
                        fontSize = 16.sp,
                        fontWeight = FontWeight.Bold,
                        color = Color.White
                    )
                }

                if (sonContact != null) {
                    Button(
                        onClick = { openDialer(sonContact) },
                        colors = ButtonDefaults.buttonColors(containerColor = SageGreen),
                        modifier = Modifier
                            .weight(1f)
                            .height(60.dp)
                            .semantics {
                                contentDescription = "${strings.callSonButton}: ${sonContact.contactName}"
                            }
                    ) {
                        Text(
                            text = strings.callSonButton,
                            fontSize = 16.sp,
                            fontWeight = FontWeight.Bold,
                            color = Color.White
                        )
                    }
                }
            }

            Spacer(modifier = Modifier.height(2.dp))
            Text(
                text = strings.trustedContactsLabel,
                fontSize = 15.sp,
                fontWeight = FontWeight.SemiBold,
                color = DeepEspresso
            )

            if (contacts.isEmpty()) {
                Text(
                    text = strings.noContactsMessage,
                    fontSize = 14.sp,
                    color = WarmMuted
                )
            } else {
                contacts.forEach { contact ->
                    OutlinedButton(
                        onClick = { openDialer(contact) },
                        modifier = Modifier
                            .fillMaxWidth()
                            .height(54.dp)
                            .semantics {
                                contentDescription = "${contact.contactName} (${contact.relationshipLabel}) ${contact.phoneNumber}"
                            }
                    ) {
                        Text(
                            text = "${contact.contactName} · ${contact.relationshipLabel}",
                            fontSize = 16.sp,
                            color = DeepEspresso
                        )
                    }
                }
            }

            if (activeStatus == "awaiting_confirmation" || activeStatus == "contact_selected") {
                OutlinedButton(
                    onClick = onCancel,
                    modifier = Modifier
                        .fillMaxWidth()
                        .height(52.dp)
                ) {
                    Text(text = strings.cancelButton, fontSize = 16.sp, color = DeepEspresso)
                }
            }
        }
    }
}
