import { useEffect, useState } from 'react';
import { ActivityIndicator, Pressable, StyleSheet, Text, TextInput, View } from 'react-native';
import { StatusBar } from 'expo-status-bar';
import { WebView } from 'react-native-webview';
import AsyncStorage from '@react-native-async-storage/async-storage';

const ESP_KEY = 'espUrl';
const DEFAULT_ESP = 'http://192.168.209.172';

// The live view, calibration and forwarding to the home server all live in the page the ESP serves;
// this app just shows it full screen (same idea as the Паметен паркинг shell).
export default function App() {
  const [esp, setEsp] = useState(null); // null = loading
  const [draft, setDraft] = useState(DEFAULT_ESP);
  const [failed, setFailed] = useState(false);
  const [editing, setEditing] = useState(false);
  const [reload, setReload] = useState(0);

  useEffect(() => {
    AsyncStorage.getItem(ESP_KEY).then((url) => {
      const u = url || DEFAULT_ESP;
      setEsp(u);
      setDraft(u);
    });
  }, []);

  async function save() {
    let url = draft.trim().replace(/\/+$/, '');
    if (!/^https?:\/\//.test(url)) url = 'http://' + url;
    if (!/^https?:\/\/[^/\s]+$/.test(url)) return;
    await AsyncStorage.setItem(ESP_KEY, url);
    setEsp(url);
    setFailed(false);
    setEditing(false);
    setReload((n) => n + 1);
  }

  if (esp === null) {
    return <View style={styles.center}><ActivityIndicator size="large" color="#2fd08a" /></View>;
  }

  if (failed || editing) {
    return (
      <View style={styles.center}>
        <StatusBar style="light" />
        <Text style={styles.title}>GY-271 сензор</Text>
        <Text style={styles.text}>
          {failed
            ? 'ESP-то не одговара. Провери дали е вклучено и дали телефонот е на истата мрежа (хотспот).'
            : 'Адреса на ESP-то (ја гледаш во Serial Monitor или во Hotspot → Connected devices).'}
        </Text>
        <TextInput
          style={styles.input}
          value={draft}
          onChangeText={setDraft}
          autoCapitalize="none"
          autoCorrect={false}
          keyboardType="url"
          placeholder={DEFAULT_ESP}
          placeholderTextColor="#5b6472"
          accessibilityLabel="Адреса на ESP-то"
        />
        <Pressable style={styles.button} onPress={save} accessibilityRole="button">
          <Text style={styles.buttonText}>{failed ? 'Пробај пак' : 'Зачувај'}</Text>
        </Pressable>
      </View>
    );
  }

  return (
    <View style={styles.fill}>
      <StatusBar style="light" />
      <WebView
        key={reload}
        source={{ uri: `${esp}/` }}
        style={styles.fill}
        originWhitelist={['*']}
        mixedContentMode="always"
        domStorageEnabled
        onError={() => setFailed(true)}
        onHttpError={() => setFailed(true)}
        startInLoadingState
        renderLoading={() => <View style={styles.center}><ActivityIndicator size="large" color="#2fd08a" /></View>}
      />
      <Pressable style={styles.gear} onPress={() => setEditing(true)} accessibilityRole="button"
        accessibilityLabel="Смени адреса на ESP-то" hitSlop={12}>
        <Text style={styles.gearText}>⚙</Text>
      </Pressable>
    </View>
  );
}

const styles = StyleSheet.create({
  fill: { flex: 1, paddingTop: 28, backgroundColor: '#0e1116' },
  center: { flex: 1, alignItems: 'center', justifyContent: 'center', padding: 24, backgroundColor: '#0e1116' },
  title: { fontSize: 26, fontWeight: '700', marginBottom: 12, color: '#e8ecf2' },
  text: { fontSize: 15, color: '#9aa4b2', textAlign: 'center', marginBottom: 16 },
  input: { width: '100%', borderWidth: 1, borderColor: '#2b3442', borderRadius: 10, padding: 12, fontSize: 16,
    color: '#e8ecf2', backgroundColor: '#171c25' },
  button: { marginTop: 14, backgroundColor: '#2fd08a', borderRadius: 24, paddingVertical: 12, paddingHorizontal: 32 },
  buttonText: { color: '#111', fontSize: 16, fontWeight: '700' },
  gear: { position: 'absolute', top: 34, right: 14, width: 44, height: 44, alignItems: 'center', justifyContent: 'center' },
  gearText: { fontSize: 22, color: '#9aa4b2' },
});
