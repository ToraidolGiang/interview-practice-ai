package com.example.interviewpractice.dto;

/** queued: số phiên đã đưa vào hàng đợi; stoppedQueueFull: dừng sớm vì hàng đợi chấm đầy; remaining: còn lại sau lượt này. */
public record RetryFailedResult(int queued, boolean stoppedQueueFull, long remaining) {
}
