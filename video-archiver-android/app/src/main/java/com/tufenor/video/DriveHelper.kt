package com.tufenor.video

import android.content.Context
import android.content.Intent
import android.net.Uri
import androidx.documentfile.provider.DocumentFile
import java.io.File

class DriveHelper(private val context: Context) {
    companion object {
        private const val PREF_NAME = "drive_prefs"
        private const val KEY_URI = "drive_folder_uri"
    }

    private val prefs get() = context.getSharedPreferences(PREF_NAME, Context.MODE_PRIVATE)

    fun getFolderUri(): Uri? {
        val s = prefs.getString(KEY_URI, null) ?: return null
        return Uri.parse(s)
    }

    fun getFolderName(): String? {
        val uri = getFolderUri() ?: return null
        return try {
            DocumentFile.fromTreeUri(context, uri)?.name
        } catch (_: Exception) { null }
    }

    fun saveFolderUri(uri: Uri) {
        context.contentResolver.takePersistableUriPermission(
            uri,
            Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_GRANT_WRITE_URI_PERMISSION
        )
        prefs.edit().putString(KEY_URI, uri.toString()).apply()
    }

    fun clearFolder() {
        prefs.edit().remove(KEY_URI).apply()
    }

    fun isConnected(): Boolean = getFolderUri() != null

    /**
     * Copies [file] to the saved Drive folder, mirroring the uploader subfolder.
     * Returns true on success. Safe to call from a background thread.
     */
    fun copyToDriveFolder(file: File): Boolean {
        val folderUri = getFolderUri() ?: return false
        val root = try { DocumentFile.fromTreeUri(context, folderUri) } catch (_: Exception) { null } ?: return false

        val parts = file.absolutePath.replace('\\', '/').split("/")
        val videosIdx = parts.lastIndexOf("videos")
        val subName = if (videosIdx >= 0 && videosIdx + 1 < parts.size - 1) parts[videosIdx + 1] else "FrequencyPost"

        val subfolder = root.findFile(subName) ?: root.createDirectory(subName) ?: root
        if (subfolder.findFile(file.name)?.isFile == true) return true  // already synced

        val mimeType = when (file.extension.lowercase()) {
            "mp4" -> "video/mp4"
            "webm" -> "video/webm"
            "jpg", "jpeg" -> "image/jpeg"
            "png" -> "image/png"
            else -> "application/octet-stream"
        }
        val doc = subfolder.createFile(mimeType, file.nameWithoutExtension) ?: return false
        return try {
            context.contentResolver.openOutputStream(doc.uri)?.use { out ->
                file.inputStream().use { it.copyTo(out) }
            }
            true
        } catch (_: Exception) { false }
    }
}
