package com.neurosketch.backend.controller;

import com.neurosketch.backend.model.DrawingSession;
import com.neurosketch.backend.repository.DrawingSessionRepository;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.CrossOrigin;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;
import java.util.Map;

/**
 * Stores and returns drawing sessions for the local desktop prototype.
 *
 * <p>There is no authentication yet, so this API must stay on localhost.
 * CORS is limited to local origins; the desktop client does not rely on it.
 * The {@code patientId} field name is kept for compatibility with existing
 * clients and stored data, but ids should be pseudonymous participant ids,
 * never real patient identifiers.
 */
@RestController
@RequestMapping("/api/v1/assessment")
@CrossOrigin(originPatterns = {"http://localhost:*", "http://127.0.0.1:*"})
public class SessionController {

    private static final Logger log = LoggerFactory.getLogger(SessionController.class);

    private final DrawingSessionRepository repository;

    public SessionController(DrawingSessionRepository repository) {
        this.repository = repository;
    }

    @PostMapping("/sessions")
    public ResponseEntity<Map<String, String>> saveSession(
            @RequestBody Map<String, String> payload) {
        String patientIdStr = payload.get("patientId");
        String rawKinematicData = payload.get("rawKinematicData");

        if (patientIdStr == null || patientIdStr.isBlank() || rawKinematicData == null) {
            return ResponseEntity.badRequest()
                    .body(Map.of("error", "Missing required payload keys."));
        }

        String testType = "UNKNOWN";
        if (patientIdStr.contains("_")) {
            String[] parts = patientIdStr.split("_");
            testType = parts[parts.length - 1];
        }

        try {
            repository.save(new DrawingSession(patientIdStr, testType, rawKinematicData));
        } catch (RuntimeException e) {
            // Log the detail server-side; do not leak exception messages to clients.
            log.error("Failed to save drawing session", e);
            return ResponseEntity.internalServerError()
                    .body(Map.of("error", "Failed to save session."));
        }

        return ResponseEntity.ok(Map.of(
                "status", "success",
                "message", "Drawing session saved."));
    }

    @GetMapping("/sessions")
    public ResponseEntity<List<DrawingSession>> getAllSessions() {
        return ResponseEntity.ok(repository.findAll());
    }
}
