package com.example.interviewpractice.entity;

import java.util.UUID;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import lombok.Getter;
import lombok.NoArgsConstructor;

/** Quyền dạng tainguyen.hanhdong, khớp bảng permissions trong V6__rbac.sql; chỉ đọc ở ứng dụng. */
@Entity
@Table(name = "permissions")
@Getter
@NoArgsConstructor
public class Permission {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    private UUID id;

    @Column(nullable = false, length = 100, updatable = false)
    private String code;

    @Column(nullable = false)
    private String description;
}
