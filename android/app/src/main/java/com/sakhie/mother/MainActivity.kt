package com.sakhie.mother

import android.Manifest
import android.content.pm.PackageManager
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.activity.viewModels
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.rounded.Language
import androidx.compose.material.icons.rounded.Mail
import androidx.compose.material.icons.rounded.Mic
import androidx.compose.material.icons.rounded.QrCodeScanner
import androidx.compose.material3.Badge
import androidx.compose.material3.BadgedBox
import androidx.compose.material3.Icon
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.NavigationBarItemDefaults
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.core.content.ContextCompat
import com.sakhie.mother.core.AppStrings
import com.sakhie.mother.core.FamilyStrings
import com.sakhie.mother.core.MusicStrings
import androidx.compose.runtime.LaunchedEffect
import com.sakhie.mother.ui.navigation.Screen
import com.sakhie.mother.ui.screens.FamilyConnectionScreen
import com.sakhie.mother.ui.screens.HomeScreen
import com.sakhie.mother.ui.screens.LanguageScreen
import com.sakhie.mother.ui.screens.MessagesScreen
import com.sakhie.mother.ui.theme.DeepEspresso
import com.sakhie.mother.ui.theme.SakhieTheme
import com.sakhie.mother.ui.theme.Terracotta
import com.sakhie.mother.ui.theme.TerracottaSoft
import com.sakhie.mother.ui.theme.WarmIvory
import com.sakhie.mother.ui.theme.WarmMuted
import com.sakhie.mother.ui.theme.WarmSurface
import com.sakhie.mother.ui.viewmodel.MainViewModel

class MainActivity : ComponentActivity() {

    private val viewModel: MainViewModel by viewModels {
        val app = application as SakhieApp
        MainViewModel.Factory(
            repository = app.repository,
            preferencesStore = app.preferencesStore,
            audioRecorder = app.audioRecorder,
            audioPlayer = app.audioPlayer
        )
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent {
            SakhieTheme {
                val state by viewModel.uiState.collectAsState()
                val strings = AppStrings.forLanguage(state.selectedLanguage)
                val familyStrings = FamilyStrings.forLanguage(state.selectedLanguage)
                val musicStrings = MusicStrings.forLanguage(state.selectedLanguage)
                val musicController = (application as SakhieApp).musicController
                val musicPlayback by musicController.state.collectAsState()

                LaunchedEffect(state.pendingMusicAction?.id) {
                    val action = state.pendingMusicAction ?: return@LaunchedEffect
                    val result = musicController.executeAction(action)
                    viewModel.onMusicActionHandled(result)
                }

                val micPermissionLauncher = rememberLauncherForActivityResult(
                    contract = ActivityResultContracts.RequestPermission()
                ) { granted ->
                    if (granted) {
                        viewModel.clearPermissionBanner()
                        viewModel.onTalkButtonTapped()
                    } else {
                        viewModel.onPermissionDenied()
                    }
                }

                val handleTalkTap = {
                    val hasPermission = ContextCompat.checkSelfPermission(
                        this,
                        Manifest.permission.RECORD_AUDIO
                    ) == PackageManager.PERMISSION_GRANTED
                    if (hasPermission) {
                        viewModel.onTalkButtonTapped()
                    } else {
                        micPermissionLauncher.launch(Manifest.permission.RECORD_AUDIO)
                    }
                }

                Scaffold(
                    modifier = Modifier
                        .fillMaxSize()
                        .background(WarmIvory),
                    containerColor = WarmIvory,
                    bottomBar = {
                        NavigationBar(containerColor = WarmSurface) {
                            NavigationBarItem(
                                selected = state.currentScreen == Screen.HOME,
                                onClick = { viewModel.navigateTo(Screen.HOME) },
                                icon = {
                                    Icon(
                                        Icons.Rounded.Mic,
                                        contentDescription = strings.navTalk,
                                        modifier = Modifier.size(30.dp)
                                    )
                                },
                                label = {
                                    Text(strings.navTalk, fontSize = 15.sp, fontWeight = FontWeight.SemiBold)
                                },
                                colors = NavigationBarItemDefaults.colors(
                                    selectedIconColor = Terracotta,
                                    selectedTextColor = Terracotta,
                                    indicatorColor = TerracottaSoft,
                                    unselectedIconColor = WarmMuted,
                                    unselectedTextColor = WarmMuted
                                )
                            )
                            NavigationBarItem(
                                selected = state.currentScreen == Screen.MESSAGES,
                                onClick = { viewModel.navigateTo(Screen.MESSAGES) },
                                icon = {
                                    BadgedBox(
                                        badge = {
                                            if (state.unreadCount > 0) {
                                                Badge(containerColor = Terracotta) {
                                                    Text(state.unreadCount.toString())
                                                }
                                            }
                                        }
                                    ) {
                                        Icon(
                                            Icons.Rounded.Mail,
                                            contentDescription = strings.navMessages,
                                            modifier = Modifier.size(30.dp)
                                        )
                                    }
                                },
                                label = {
                                    Text(strings.navMessages, fontSize = 15.sp, fontWeight = FontWeight.SemiBold)
                                },
                                colors = NavigationBarItemDefaults.colors(
                                    selectedIconColor = Terracotta,
                                    selectedTextColor = Terracotta,
                                    indicatorColor = TerracottaSoft,
                                    unselectedIconColor = WarmMuted,
                                    unselectedTextColor = WarmMuted
                                )
                            )
                            NavigationBarItem(
                                selected = state.currentScreen == Screen.FAMILY,
                                onClick = { viewModel.navigateTo(Screen.FAMILY) },
                                icon = {
                                    Icon(
                                        Icons.Rounded.QrCodeScanner,
                                        contentDescription = familyStrings.navFamily,
                                        modifier = Modifier.size(30.dp)
                                    )
                                },
                                label = {
                                    Text(familyStrings.navFamily, fontSize = 15.sp, fontWeight = FontWeight.SemiBold)
                                },
                                colors = NavigationBarItemDefaults.colors(
                                    selectedIconColor = Terracotta,
                                    selectedTextColor = Terracotta,
                                    indicatorColor = TerracottaSoft,
                                    unselectedIconColor = WarmMuted,
                                    unselectedTextColor = WarmMuted
                                )
                            )
                            NavigationBarItem(
                                selected = state.currentScreen == Screen.LANGUAGE,
                                onClick = { viewModel.navigateTo(Screen.LANGUAGE) },
                                icon = {
                                    Icon(
                                        Icons.Rounded.Language,
                                        contentDescription = strings.navLanguage,
                                        modifier = Modifier.size(30.dp)
                                    )
                                },
                                label = {
                                    Text(strings.navLanguage, fontSize = 15.sp, fontWeight = FontWeight.SemiBold)
                                },
                                colors = NavigationBarItemDefaults.colors(
                                    selectedIconColor = Terracotta,
                                    selectedTextColor = Terracotta,
                                    indicatorColor = TerracottaSoft,
                                    unselectedIconColor = WarmMuted,
                                    unselectedTextColor = WarmMuted
                                )
                            )
                        }
                    }
                ) { padding ->
                    Box(
                        modifier = Modifier
                            .fillMaxSize()
                            .padding(padding)
                    ) {
                        when (state.currentScreen) {
                            Screen.HOME -> HomeScreen(
                                state = state,
                                strings = strings,
                                onTalkClick = handleTalkTap,
                                onStopPlayback = { viewModel.stopAllPlayback() },
                                onOpenMessages = { viewModel.navigateTo(Screen.MESSAGES) },
                                onRequestPermission = {
                                    micPermissionLauncher.launch(Manifest.permission.RECORD_AUDIO)
                                },
                                musicPlayback = musicPlayback,
                                musicStrings = musicStrings,
                                onMusicTogglePlayPause = { musicController.togglePlayPause() },
                                onMusicPrevious = { musicController.previous() },
                                onMusicNext = { musicController.next() },
                                onMusicStop = { musicController.stop() }
                            )
                            Screen.MESSAGES -> MessagesScreen(
                                state = state,
                                strings = strings,
                                onRefresh = { viewModel.refreshMessages() },
                                onPlayMessage = { viewModel.onPlayMessageClicked(it) }
                            )
                            Screen.FAMILY -> FamilyConnectionScreen(
                                language = state.selectedLanguage,
                                preferencesStore = (application as SakhieApp).preferencesStore
                            )
                            Screen.LANGUAGE -> LanguageScreen(
                                selectedLanguage = state.selectedLanguage,
                                strings = strings,
                                onSelectLanguage = { viewModel.selectLanguage(it) }
                            )
                        }
                    }
                }
            }
        }
    }

    override fun onStop() {
        super.onStop()
        viewModel.onAppBackgrounded()
    }
}
