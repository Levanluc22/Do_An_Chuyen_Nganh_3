#ifndef RobotArm_h
#define RobotArm_h

#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_PWMServoDriver.h>
#define SERVO_GAC_A_KENH  0  
#define SERVO_GAC_B_KENH  3  

#define GOC_CHO_A      0 
#define GOC_GAC_A    120  

#define GOC_CHO_B    155  
#define GOC_GAC_B    70   

#define TOC_DO_GAC_CHAM  3

#define SG90_MIN 150
#define SG90_MAX 600

void initHeThongGac();
void thucHienGacA_CoTre(); 
void thucHienGacB_CoTre();

#endif